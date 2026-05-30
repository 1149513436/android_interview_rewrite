# 20 Android 开源库分析面试 理解版

> 对应 PDF：第 132 页开始，`Android 开源库分析面试`，截止第 166 页 `EventBus`，随后进入 Java 篇。
>
> 开源库源码题不要追求背每一行源码。面试中更有价值的是讲清楚：入口、核心流程、关键设计模式、为什么这样设计。

## 1. HTTP 与缓存理论

### 1.1 HTTP 缓存策略

HTTP 缓存分两类：

```text
强制缓存
协商缓存
```

浏览器或客户端先看强制缓存是否命中，如果没命中，再走协商缓存。

### 1.2 强制缓存

强制缓存不需要请求服务器，直接用本地缓存。

常见响应头：

```text
Cache-Control: max-age=3600
Expires: ...
```

`Cache-Control` 优先级高于 `Expires`。

常见指令：

- `max-age`：缓存有效秒数。
- `no-cache`：需要协商验证。
- `no-store`：不缓存。
- `private`：只允许客户端缓存。
- `public`：可被代理缓存。

### 1.3 协商缓存

本地缓存过期后，向服务器验证资源是否变化。

常见：

```text
ETag / If-None-Match
Last-Modified / If-Modified-Since
```

如果没变：

```text
304 Not Modified
```

客户端继续使用本地缓存。

面试表达：

```text
强制缓存命中时不发请求，协商缓存会发请求验证资源是否变化。ETag 精度高于 Last-Modified，更适合内容校验。
```

## 2. OkHttp

### 2.1 OkHttp 请求流程

核心对象：

- `OkHttpClient`
- `Request`
- `Call`
- `Dispatcher`
- `Interceptor`
- `ConnectionPool`

基本流程：

```text
OkHttpClient.newCall(request)
Call.execute/enqueue
Dispatcher 调度
Interceptor 责任链
网络连接
读写响应
回调结果
```

OkHttp 最核心设计是：

```text
拦截器责任链。
```

### 2.2 OkHttpClient

`OkHttpClient` 保存全局配置：

- 连接池。
- Dispatcher。
- 拦截器。
- 超时。
- 缓存。
- DNS。
- CookieJar。
- 证书配置。

一般项目里复用单例 `OkHttpClient`，因为连接池和线程池可以复用。

### 2.3 同步请求

```kotlin
val response = client.newCall(request).execute()
```

特点：

- 当前线程阻塞。
- 不能在主线程执行。
- 适合后台线程或测试。

### 2.4 异步请求

```kotlin
client.newCall(request).enqueue(object : Callback {
    override fun onResponse(call: Call, response: Response) {}
    override fun onFailure(call: Call, e: IOException) {}
})
```

特点：

- Dispatcher 放入异步队列。
- 线程池执行。
- 回调不在主线程。

### 2.5 CacheInterceptor 缓存处理

缓存拦截器负责：

- 判断请求能不能用缓存。
- 判断缓存是否新鲜。
- 必要时发条件请求。
- 304 时合并缓存响应和网络响应。

简化流程：

```text
查缓存
根据 Cache-Control 判断策略
可直接用则返回缓存
否则发网络请求
如果 304，复用缓存 body
否则更新缓存
```

### 2.6 ConnectInterceptor 和连接池

ConnectInterceptor 负责找连接。

连接池复用 TCP/TLS 连接，减少握手成本。

大致：

```text
找可复用连接
没有则新建连接
建立 TCP/TLS
把连接交给后续拦截器
```

面试表达：

```text
OkHttp 请求核心是责任链。Retry 处理重试重定向，Bridge 补全请求头，Cache 处理缓存，Connect 建立或复用连接，CallServer 真正读写网络。
```

## 3. Retrofit

### 3.1 基本使用

Retrofit 让我们用接口描述 HTTP API：

```kotlin
interface Api {
    @GET("users/{id}")
    suspend fun getUser(@Path("id") id: String): User
}
```

创建：

```kotlin
val retrofit = Retrofit.Builder()
    .baseUrl("https://api.example.com/")
    .client(okHttpClient)
    .addConverterFactory(GsonConverterFactory.create())
    .build()

val api = retrofit.create(Api::class.java)
```

### 3.2 Retrofit 构建过程

Builder 中主要配置：

- baseUrl。
- callFactory，通常是 OkHttpClient。
- converterFactories。
- callAdapterFactories。
- callbackExecutor。

`build()` 后生成 Retrofit 对象。

### 3.3 创建网络接口实例

核心是动态代理：

```text
retrofit.create(Api.class)
  -> Proxy.newProxyInstance
  -> InvocationHandler
```

当调用接口方法时：

```text
解析方法注解
构建 ServiceMethod
解析参数注解
生成 OkHttp Request
通过 OkHttp 发请求
用 Converter 解析响应
用 CallAdapter 适配返回类型
```

### 3.4 Retrofit 核心对象

- `ServiceMethod`：描述一个接口方法如何变成请求。
- `RequestFactory`：根据注解创建请求。
- `Converter`：JSON/XML/字符串转换。
- `CallAdapter`：适配 `Call`、RxJava、协程等。
- `OkHttpCall`：真正调用 OkHttp。

面试表达：

```text
Retrofit 本身不负责网络请求，它通过动态代理把接口方法转成 HTTP 请求，底层交给 OkHttp。注解解析生成请求，Converter 负责数据转换，CallAdapter 负责适配返回类型。
```

## 4. Glide

### 4.1 基本使用

```kotlin
Glide.with(fragment)
    .load(url)
    .placeholder(R.drawable.placeholder)
    .into(imageView)
```

三段：

```text
with：绑定生命周期
load：指定数据源
into：启动请求并显示
```

### 4.2 with(context)

`with` 返回 `RequestManager`。

重点：

```text
Glide 会根据传入 Activity/Fragment 绑定生命周期。
```

页面 stop 时暂停请求，destroy 时清理请求，避免页面销毁后图片还回调。

### 4.3 load(url)

`load` 只是构建请求模型，不一定马上执行。

它支持：

- URL
- File
- Uri
- resource id
- byte array

### 4.4 into(imageView)

`into` 才真正启动请求。

大致流程：

```text
检查当前 ImageView 是否有旧请求
取消旧请求
创建新请求
查活动资源
查内存缓存
查磁盘缓存
网络加载
解码转换
显示到 ImageView
```

### 4.5 Glide 缓存

常见层级：

- ActiveResources：正在使用的资源。
- MemoryCache：内存 LRU。
- Resource Disk Cache：转换后的资源。
- Data Disk Cache：原始数据。

面试表达：

```text
Glide 的设计重点是生命周期感知、请求复用和多级缓存。with 绑定生命周期，into 处理 ImageView 复用，缓存从活动资源、内存、磁盘逐级查找。
```

## 5. EventBus

### 5.1 基本概念

EventBus 是事件总线。

角色：

- Publisher：发布事件。
- Subscriber：订阅事件。
- Event：事件对象。

使用：

```kotlin
EventBus.getDefault().register(this)
EventBus.getDefault().post(LoginEvent())
EventBus.getDefault().unregister(this)
```

订阅：

```kotlin
@Subscribe(threadMode = ThreadMode.MAIN)
fun onLogin(event: LoginEvent) {
}
```

### 5.2 register 源码理解

注册时做的事：

```text
扫描订阅者类中的 @Subscribe 方法
记录 Event 类型 -> 订阅方法
保存订阅者实例
处理 sticky 事件
```

为了性能，EventBus 会缓存订阅方法查找结果。

### 5.3 post 源码理解

发布事件：

```text
根据事件类型找到订阅者列表
根据 threadMode 决定在哪个线程执行
反射调用订阅方法
```

线程模式：

| ThreadMode | 含义 |
|---|---|
| POSTING | 发布线程执行 |
| MAIN | 主线程执行 |
| BACKGROUND | 后台线程执行 |
| ASYNC | 独立异步执行 |

### 5.4 unregister

注销时：

```text
从事件类型映射中移除该订阅者
避免页面销毁后继续收到事件
```

如果忘记注销：

- 可能内存泄漏。
- 可能重复收到事件。
- 可能操作已销毁页面。

### 5.5 sticky 事件

`postSticky` 会保存最后一次事件。

之后新注册的订阅者也能收到。

适合：

- 登录状态。
- 初始化结果。

但要谨慎清理，否则可能收到过期事件。

### 5.6 EventBus 现在怎么评价

EventBus 优点：

- 解耦直接调用。
- 使用简单。
- 适合全局低频事件。

缺点：

- 调用链不清晰。
- 事件多了难维护。
- 生命周期问题。
- 类型和来源不直观。

现代项目更倾向：

- ViewModel/StateFlow。
- Fragment Result API。
- 明确接口回调。
- 路由结果回传。

面试表达：

```text
EventBus 适合低频全局事件，但不适合滥用成业务通信主干。现在我会优先用 ViewModel、Flow 或明确接口，只有跨层级低频通知才考虑事件总线。
```

## 6. 开源库源码题通用回答模板

```text
我会先讲这个库解决什么问题；
再讲入口 API；
然后讲核心流程；
再讲关键设计模式；
最后讲项目中使用时的注意点。
```

例如 OkHttp：

```text
OkHttp 解决 HTTP 请求和连接复用问题。入口是 OkHttpClient.newCall，核心是拦截器责任链，缓存、连接、请求发送都在不同拦截器中完成。项目里要复用 OkHttpClient，并配置超时、缓存、日志和证书。
```

例如 Retrofit：

```text
Retrofit 解决接口声明式请求问题。入口是 retrofit.create，核心是动态代理和注解解析，底层请求交给 OkHttp，响应通过 Converter 转换，返回类型由 CallAdapter 适配。
```

例如 Glide：

```text
Glide 解决图片加载、缓存、生命周期和列表复用问题。with 绑定生命周期，load 指定数据源，into 启动请求，多级缓存减少重复加载。
```

## 7. Kotlin / Java 代码对照

### 7.1 OkHttp 异步请求

Kotlin：

```kotlin
val request = Request.Builder()
    .url("https://example.com")
    .build()

client.newCall(request).enqueue(object : Callback {
    override fun onFailure(call: Call, e: IOException) {
    }

    override fun onResponse(call: Call, response: Response) {
        response.close()
    }
})
```

Java：

```java
Request request = new Request.Builder()
        .url("https://example.com")
        .build();

client.newCall(request).enqueue(new Callback() {
    @Override
    public void onFailure(Call call, IOException e) {
    }

    @Override
    public void onResponse(Call call, Response response) {
        response.close();
    }
});
```

### 7.2 Retrofit 接口

Kotlin：

```kotlin
interface Api {
    @GET("users/{id}")
    suspend fun getUser(@Path("id") id: String): User
}
```

Java：

```java
public interface Api {
    @GET("users/{id}")
    Call<User> getUser(@Path("id") String id);
}
```

### 7.3 Glide 加载图片

Kotlin：

```kotlin
Glide.with(fragment)
    .load(url)
    .placeholder(R.drawable.placeholder)
    .into(imageView)
```

Java：

```java
Glide.with(fragment)
        .load(url)
        .placeholder(R.drawable.placeholder)
        .into(imageView);
```

### 7.4 EventBus 订阅

Kotlin：

```kotlin
@Subscribe(threadMode = ThreadMode.MAIN)
fun onLogin(event: LoginEvent) {
    renderLoginState(event)
}
```

Java：

```java
@Subscribe(threadMode = ThreadMode.MAIN)
public void onLogin(LoginEvent event) {
    renderLoginState(event);
}
```
