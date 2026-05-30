# 09 WebView 理解版

> 对应 PDF：第 42 页开始，`WebView` 章节。
>
> 这一节面试不是单纯问 API，而是在问：`WebView` 为什么慢、Native 和 JS 怎么通信、通信为什么危险、如何设计一个安全的 JSBridge。

## 0. WebView 的理解主线

`WebView` 可以理解成 App 内嵌的浏览器容器。它让 Android 页面可以加载 H5，但也把浏览器世界的问题带进了 App：

- 首次打开慢：因为要初始化浏览器内核。
- 加载链路长：DNS、TCP/TLS、HTML、CSS、JS、图片、接口都可能慢。
- Native 和 JS 通信复杂：两边运行环境不同。
- 安全风险高：H5 内容可能不可信，JS Bridge 可能暴露 Native 能力。
- 生命周期容易泄漏：`WebView` 很重，持有 Context、线程、缓存、页面状态。

面试回答要围绕这几条线，而不是只背“预加载 WebView”。

## 1. 如何提高 WebView 加载速度

### 1.1 先分清慢在哪里

`WebView` 打开慢通常不是一个原因，而是一条链路：

```text
创建 WebView
初始化浏览器内核
建立网络连接
下载 HTML
解析 HTML
加载 CSS / JS / 图片
执行 JS
请求业务接口
渲染首屏
```

所以优化也要分层：

- 容器启动慢：优化 WebView 初始化。
- 网络慢：优化 DNS、连接复用、缓存、离线包。
- H5 资源慢：优化静态资源、脚本执行、包体积。
- 后端接口慢：Native 预请求或服务端分块输出。
- 首屏渲染慢：骨架屏、关键资源优先、延迟非首屏资源。

### 1.2 预加载 WebView

PDF 里提到的“全局 WebView”本质是在用户真正打开 H5 页面前，提前完成 WebView 创建和内核初始化。

例如 App 启动后空闲时创建一个 WebView：

```kotlin
// 思路示例，不建议照抄成全局单例直接复用所有页面
val webView = WebView(appContext)
webView.loadUrl("about:blank")
```

优点：

- 减少首次打开 H5 的白屏时间。
- 把内核初始化成本前移到空闲阶段。

风险：

- 额外占用内存。
- 持有错误 Context 容易泄漏 Activity。
- 页面复用时要清理历史、JS 状态、Cookie、表单、回调。
- 多业务共用一个 WebView 容器，状态隔离很难。

更稳妥的说法：

```text
可以做 WebView 预创建或 WebView 池，但要控制池大小，并做好页面状态清理和生命周期释放。
```

### 1.3 Native 预请求 H5 数据

很多 H5 首屏慢，是因为页面初始化后才发接口：

```text
WebView 初始化
加载 HTML
执行 JS
JS 发接口
接口返回
渲染数据
```

可以让 Native 在初始化 WebView 的同时请求首屏接口：

```text
Native 创建 WebView
Native 同时请求首屏数据
H5 初始化完成后向 Native 取数据
```

这相当于并行化：

```text
WebView 初始化时间
网络请求时间
```

优点：

- 缩短首屏等待时间。

缺点：

- Native 和 H5 要约定接口。
- 数据缓存、过期、失败重试要设计清楚。
- 容易让 Native 承担过多 H5 业务逻辑。

### 1.4 离线包和资源缓存

H5 页面中很多静态资源可以离线化：

- HTML 模板
- CSS
- JS 框架
- 图片资源

思路：

```text
App 内置或下载离线包
WebView 加载本地资源
动态数据仍走接口
```

优点：

- 减少网络下载。
- 弱网下更稳定。
- 版本可控。

注意点：

- 离线包更新策略。
- 资源完整性校验。
- 回滚机制。
- file/content 协议安全限制。

### 1.5 DNS 和连接优化

PDF 提到“让 WebView 使用和 Native API 相同域名”，这个思路是为了复用系统 DNS 缓存和连接经验。

可做的优化：

- H5 静态资源和 API 域名合理收敛，减少 DNS 次数。
- 使用 HTTPS 连接复用。
- 关键资源使用缓存头。
- Native 侧提前解析 DNS。
- 弱网下监控 DNS、建连、TLS、首包时间。

### 1.6 JS 执行优化

H5 页面慢不一定是网络慢，也可能是 JS 执行慢。

优化思路：

- 拆分首屏 JS 和非首屏 JS。
- 减少首屏同步脚本。
- 避免首屏大量 DOM 操作。
- 框架代码可缓存或离线。
- 复杂计算尽量不要阻塞首屏。

### 1.7 面试回答版

```text
WebView 加载速度优化要先定位慢在哪一段。

如果是首次打开慢，主要是 WebView 创建和内核初始化慢，可以做 WebView 预创建或 WebView 池，但要注意内存和状态清理。

如果是网络慢，可以做 DNS 优化、连接复用、静态资源缓存、离线包。

如果是业务数据慢，可以在 Native 初始化 WebView 的同时预请求首屏数据，H5 初始化完成后直接取 Native 缓存结果。

如果是脚本执行慢，要优化 H5 首屏资源，拆分 JS，延迟非关键资源。
```

## 2. WebView 与 JS 的交互

### 2.1 Android 调用 JS

常见两种方式：

```kotlin
webView.loadUrl("javascript:window.test('hello')")
```

和：

```kotlin
webView.evaluateJavascript("window.test('hello')") { result ->
    // JS 执行结果
}
```

区别：

| 方式 | 特点 | 使用场景 |
|---|---|---|
| `loadUrl("javascript:...")` | 老方式，无直接返回值，可能刷新历史行为受影响 | 兼容旧系统 |
| `evaluateJavascript` | Android 4.4+，异步拿返回值，效率更好 | 新项目优先 |

面试可以说：

```text
Android 调 JS 新项目一般优先 evaluateJavascript，因为它不会像 loadUrl 那样走加载 URL 的流程，并且可以拿到 JS 返回结果。
```

### 2.2 JS 调 Android

常见方式有三类：

1. `addJavascriptInterface`
2. 拦截 URL Scheme
3. 拦截 `alert/confirm/prompt`

#### addJavascriptInterface

Android 注入对象：

```kotlin
class JsApi {
    @JavascriptInterface
    fun openPage(url: String) {
        // Native 处理
    }
}

webView.addJavascriptInterface(JsApi(), "Android")
```

JS 调用：

```javascript
Android.openPage("app://detail?id=1")
```

优点：

- 调用简单。
- 像调用普通 JS 对象一样。

风险：

- 暴露 Native 方法给 JS。
- 如果加载不可信网页，可能被恶意调用。
- Android 4.2 以前存在任意代码执行风险。

#### URL Scheme 拦截

JS 发起一个约定 URL：

```javascript
location.href = "jsbridge://openPage?url=xxx"
```

Android 拦截：

```kotlin
override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
    val uri = request.url
    if (uri.scheme == "jsbridge") {
        // 解析 host、path、query
        return true
    }
    return false
}
```

优点：

- 不直接暴露 Java 对象。
- Android/iOS 可以约定统一协议。

缺点：

- URL 长度有限。
- 参数编码复杂。
- 回调结果需要额外机制。

#### prompt 拦截

早期为了绕开 `addJavascriptInterface` 的漏洞，会让 JS 调 `prompt`，Native 在 `onJsPrompt` 里拦截。

这种方式现在不算首选，但理解它有助于理解 JSBridge：

```text
JS 把方法名、参数、callbackId 塞进 prompt
Native 拦截 prompt
Native 执行对应方法
Native 再回调 JS
```

## 3. WebView 的漏洞

### 3.1 addJavascriptInterface 任意代码执行漏洞

Android 4.2 以前，`addJavascriptInterface` 暴露对象后，JS 可能通过反射调用到不该调用的方法，甚至触达 `Runtime.exec`。

Android 4.2 之后要求暴露给 JS 的方法必须加：

```java
@JavascriptInterface
```

但这不等于绝对安全。现代项目仍然要：

- 只给可信域名启用 JSBridge。
- 不要给第三方网页注入敏感接口。
- Bridge 方法要做参数校验。
- 敏感能力需要登录态、签名、白名单或二次确认。

### 3.2 密码明文存储风险

旧版本 WebView 可能有保存密码能力。建议关闭不必要的表单密码保存：

```kotlin
webView.settings.savePassword = false // 老 API，现代版本已废弃/无效，但面试可说明历史问题
```

更现代的关注点是：

- 不在 H5 中明文保存敏感 token。
- Cookie 设置 `HttpOnly`、`Secure`、`SameSite`。
- Native 和 H5 的 token 传递要有边界。

### 3.3 file 协议风险

如果允许 `file://` 页面执行 JS，并且允许它访问其他 file 或网络资源，可能导致本地文件泄露或攻击扩大。

安全配置：

```kotlin
webView.settings.allowFileAccess = false
webView.settings.allowFileAccessFromFileURLs = false
webView.settings.allowUniversalAccessFromFileURLs = false
```

如果业务必须加载本地离线包，要尽量：

- 使用 `https` 或 `WebViewAssetLoader` 映射本地资源。
- 限制本地资源访问范围。
- 禁止不可信本地页面执行敏感 JSBridge。

### 3.4 URL 加载白名单

如果一个 `WebViewActivity` 直接从外部 Intent 取 URL 并加载：

```kotlin
webView.loadUrl(intent.dataString)
```

其他 App 就可能传入恶意 URL。

正确思路：

- Activity exported 谨慎设置。
- 校验 scheme，只允许 `https`。
- 校验 host 白名单。
- 禁止加载 `file://`、`javascript:` 等危险 scheme。

## 4. JSBridge 原理

### 4.1 JSBridge 要解决什么

JSBridge 是一套 Native 和 H5 的双向通信协议。

它不只是“JS 调 Android”，还要解决：

- 方法注册
- 参数序列化
- 异步回调
- 错误处理
- Android/iOS 双端统一协议
- 安全校验

### 4.2 JS 调 Native 的常见实现

两种主流：

```text
注入 API：addJavascriptInterface
协议拦截：URL Scheme / iframe / prompt
```

协议拦截常见流程：

```text
JS 生成 callId
JS 把方法名、参数、callId 放入消息队列
JS 触发一个特殊 URL
Native 拦截 URL
Native 从 JS 拉取消息或解析 URL
Native 执行方法
Native 调 JS 回传 callId 对应结果
```

### 4.3 Native 调 JS

Native 调 JS 常用：

```kotlin
webView.evaluateJavascript(
    "window.WebViewJavascriptBridge._handleMessageFromNative($json)"
) { result ->
}
```

JS 根据 `callbackId` 找到对应回调执行。

### 4.4 面试回答版

```text
JSBridge 本质是一套 Native 和 JS 的通信协议。

JS 调 Native 可以通过 addJavascriptInterface 注入对象，也可以通过 URL Scheme、iframe、prompt 等方式触发 Native 拦截。

Native 调 JS 一般用 evaluateJavascript。

一个完整 JSBridge 通常会维护 callbackId，把方法名、参数、回调 id 封装成消息。Native 执行完后再调用 JS，把结果和 callbackId 传回去，JS 根据 callbackId 找到原回调。

安全上要限制域名白名单、校验参数、避免给不可信页面暴露敏感接口，并限制 file 协议访问。
```

## 5. 项目里怎么说

```text
我们项目里 WebView 优化主要从启动、资源和安全三方面做。

启动上会在合适时机预热 WebView，避免用户打开 H5 时才初始化内核；
资源上会使用离线包和缓存策略，首屏数据可以由 Native 预请求；
通信上通过统一 JSBridge 协议，Native 方法只对可信域名开放，并做参数校验和 URL 白名单。

同时 WebView 生命周期上会注意 destroy、移除父容器、停止加载，避免 Activity 泄漏。
```

## 6. Kotlin / Java 代码对照

### 6.1 Android 调 JS

Kotlin：

```kotlin
webView.evaluateJavascript("window.onNativeResult('hello')") { result ->
    Log.d("WebView", "js result = $result")
}
```

Java：

```java
webView.evaluateJavascript("window.onNativeResult('hello')", result -> {
    Log.d("WebView", "js result = " + result);
});
```

### 6.2 JS 调 Android：addJavascriptInterface

Kotlin：

```kotlin
class JsApi {
    @JavascriptInterface
    fun openPage(url: String) {
        Log.d("JsApi", "openPage: $url")
    }
}

webView.addJavascriptInterface(JsApi(), "Android")
```

Java：

```java
public class JsApi {
    @JavascriptInterface
    public void openPage(String url) {
        Log.d("JsApi", "openPage: " + url);
    }
}

webView.addJavascriptInterface(new JsApi(), "Android");
```

### 6.3 拦截 URL Scheme

Kotlin：

```kotlin
webView.webViewClient = object : WebViewClient() {
    override fun shouldOverrideUrlLoading(
        view: WebView,
        request: WebResourceRequest
    ): Boolean {
        val uri = request.url
        if (uri.scheme == "jsbridge") {
            handleBridge(uri)
            return true
        }
        return false
    }
}
```

Java：

```java
webView.setWebViewClient(new WebViewClient() {
    @Override
    public boolean shouldOverrideUrlLoading(
            WebView view,
            WebResourceRequest request
    ) {
        Uri uri = request.getUrl();
        if ("jsbridge".equals(uri.getScheme())) {
            handleBridge(uri);
            return true;
        }
        return false;
    }
});
```

### 6.4 WebView 安全配置

Kotlin：

```kotlin
webView.settings.apply {
    javaScriptEnabled = true
    allowFileAccess = false
    allowFileAccessFromFileURLs = false
    allowUniversalAccessFromFileURLs = false
}
```

Java：

```java
WebSettings settings = webView.getSettings();
settings.setJavaScriptEnabled(true);
settings.setAllowFileAccess(false);
settings.setAllowFileAccessFromFileURLs(false);
settings.setAllowUniversalAccessFromFileURLs(false);
```
