# 19 Android 进阶延伸点 理解版

> 对应 PDF：第 112 页开始，`Android进阶延伸点`，截止第 128 页。
>
> 这一章的问题比较散，适合按能力域理解：测试稳定性、包体积、多渠道、插件化/组件化、签名与系统版本、布局动画、图片网络库、热修复与 NDK。

## 1. 如何进行单元测试，如何保证 App 稳定

测试分层：

| 类型 | 测什么 |
|---|---|
| 单元测试 | ViewModel、UseCase、Repository 逻辑 |
| 集成测试 | 数据库、网络 mock、模块协作 |
| UI 测试 | 页面交互流程 |
| 自动化回归 | 核心链路稳定性 |
| 线上监控 | Crash、ANR、业务成功率 |

单元测试重点：

- 逻辑从 Activity/Fragment 抽出来。
- 依赖接口化，方便 mock。
- 协程使用 TestDispatcher。
- 网络层用 MockWebServer。

稳定性保障：

- 灰度发布。
- Crash/ANR 监控。
- 关键业务埋点。
- 远程开关和降级。
- 自动化测试和代码评审。

面试表达：

```text
App 稳定性不能只靠测试，要有开发期单元测试、发布前自动化回归、线上监控、灰度和异常止损。
```

## 2. Android 中如何查看一个对象的回收情况

常见方法：

- Android Studio Profiler 看 heap。
- dump hprof，用 MAT/Profiler 分析引用链。
- LeakCanary 自动检测泄漏。
- 使用弱引用配合 GC 观察对象是否释放。

示例思路：

```kotlin
val ref = WeakReference(activity)
activity.finish()
System.gc()
// 之后观察 ref.get() 是否为 null
```

但实际排查更推荐 LeakCanary，因为它能给出引用链。

## 3. APK 大小如何压缩

方向：

- R8/ProGuard 删除无用代码。
- shrinkResources 删除无用资源。
- 图片转 WebP/AVIF。
- Vector 替代多密度小图。
- so 按 ABI 拆分。
- 删除无用语言资源。
- 动态特性模块。
- 资源在线下发。

构建配置：

```gradle
minifyEnabled true
shrinkResources true
```

长期治理：

- CI 监控包体积变化。
- 大资源准入。
- 每个版本输出体积 diff。

## 4. 如何通过 Gradle 配置多渠道包

常用：

```gradle
productFlavors {
    yingyongbao {
        dimension "channel"
        manifestPlaceholders = [CHANNEL_VALUE: "yingyongbao"]
    }
    huawei {
        dimension "channel"
        manifestPlaceholders = [CHANNEL_VALUE: "huawei"]
    }
}
```

也可以使用：

- flavor 维度。
- manifestPlaceholders。
- BuildConfig 字段。
- 渠道包工具。

面试注意：

```text
多渠道不只是打包，还要考虑渠道统计、配置差异、签名一致性和自动化发布。
```

## 5. 插件化原理分析

插件化要解决：

```text
不安装新 APK，也能加载外部模块代码和资源。
```

核心点：

1. 加载插件 dex：`DexClassLoader`。
2. 加载插件资源：创建插件 `AssetManager/Resources`。
3. 启动插件 Activity：占坑 Activity + Hook AMS/Instrumentation。
4. 管理插件生命周期。

难点：

- 四大组件需要在 Manifest 注册。
- 资源 id 冲突。
- 类加载隔离。
- Android 版本兼容。
- 隐藏 API 限制。

面试表达：

```text
插件化核心是动态加载 dex 和资源，并通过占坑或 Hook 方式绕过四大组件必须预注册的问题。它能做动态模块和热部署，但兼容成本很高。
```

## 6. 组件化原理

组件化解决：

```text
大型项目模块耦合高、编译慢、多人协作冲突。
```

做法：

- 按业务拆 module。
- 公共能力下沉 base/common。
- 模块间通过接口、路由、事件通信。
- 每个业务模块可独立运行。
- 主 app 负责组装。

关键：

```text
模块之间不能互相直接依赖实现。
```

## 7. 跨组件通信

常见方式：

- 路由框架：按 path 跳转页面。
- 接口下沉：服务接口放公共模块，实现由业务模块提供。
- 事件总线：低频全局事件。
- 依赖注入：Hilt/Koin 管理实现。
- Mediator 中间层。

面试表达：

```text
组件间通信要避免业务模块互相依赖。页面跳转用路由，能力调用用接口服务化，公共数据通过基础模块或统一状态管理。
```

## 8. 组件化中路由、埋点的实现

路由：

```text
path -> 目标页面/服务
```

一般通过注解处理器在编译期生成路由表：

```text
@Route(path="/order/detail")
OrderDetailActivity
```

运行时根据 path 找到目标。

埋点：

- 手动埋点：精准但侵入。
- AOP/插桩：统一但要注意误报。
- 路由层埋点：页面跳转统一采集。
- View 点击统一 hook：成本低但语义弱。

## 9. Hook 以及插桩技术

Hook：

```text
运行时替换或代理系统/框架对象，改变执行流程。
```

插桩：

```text
编译期或字节码阶段向代码插入逻辑。
```

常见用途：

- 埋点。
- 性能监控。
- 权限检测。
- 插件化/热修复。

风险：

- 兼容性。
- 调试困难。
- Android 版本限制。
- 影响构建速度。

## 10. Android 签名机制

签名作用：

- 证明 APK 来源。
- 保证 APK 未被篡改。
- 应用升级校验签名一致。
- signature 权限校验。

安装更新时：

```text
包名相同，签名必须一致，才能覆盖安装。
```

## 11. v1/v2/v3 签名区别

v1：

- JAR 签名。
- 校验单个文件。
- Android 7.0 前主要方式。

v2：

- APK Signature Scheme v2。
- 对整个 APK 签名。
- 校验更快，安全性更好。
- Android 7.0 引入。

v3：

- Android 9.0 引入。
- 支持密钥轮换能力。

面试表达：

```text
v1 是传统 JAR 签名，v2 对整个 APK 签名，安全性和安装校验效率更好，v3 在 v2 基础上支持密钥轮换。
```

## 12. Android 5.0 到 10.0 大变化

可按版本记核心点：

- 5.0：Material Design、ART、JobScheduler。
- 6.0：运行时权限、Doze。
- 7.0：多窗口、FileProvider、v2 签名。
- 8.0：后台执行限制、通知渠道。
- 9.0：限制明文 HTTP、隐藏 API 限制加强、v3 签名。
- 10.0：分区存储、隐私限制、后台定位限制。

## 13. MeasureSpec

`MeasureSpec` 是父容器传给子 View 的测量约束。

由两部分组成：

```text
mode + size
```

mode：

- `EXACTLY`：确定大小，对应固定 dp 或 match_parent。
- `AT_MOST`：最大不能超过，对应 wrap_content。
- `UNSPECIFIED`：不限制，少见。

自定义 View 支持 `wrap_content` 时，要在 `AT_MOST` 下给默认尺寸。

## 14. 常用布局类型和效率

常用：

- LinearLayout：线性排列。
- FrameLayout：层叠，简单高效。
- RelativeLayout：相对定位，可能多次测量。
- ConstraintLayout：复杂布局减少层级。
- RecyclerView：列表。
- ScrollView/NestedScrollView：滚动容器。

效率看：

```text
层级深度 + 测量次数 + 过度绘制
```

不要绝对说某个布局一定最优。

## 15. Animation 和 Animator 区别

View Animation：

- 只改变显示效果。
- 不改变真实属性。
- 点击区域不随动画后位置改变。

Property Animator：

- 改变对象属性。
- 更灵活。
- 可操作任意对象属性。

面试表达：

```text
补间动画主要影响绘制表现，属性动画会真实改变属性值，所以现代复杂动画更常用 Animator。
```

## 16. 图片加载库 Glide 源码设计哪里微妙

可从几个点说：

- `with(context)` 绑定生命周期。
- `load` 构建请求。
- `into` 启动请求并绑定目标。
- 多级缓存：活动资源、内存缓存、磁盘缓存。
- 根据 ImageView 尺寸解码。
- 列表复用时取消旧请求。

面试表达：

```text
Glide 微妙的地方是生命周期绑定和缓存体系。它通过 RequestManager 跟随 Activity/Fragment 生命周期，在页面停止或销毁时暂停/清理请求，避免回调错误页面。
```

## 17. 如何绕过 Android 9.0 限制

这里通常指隐藏 API 限制或明文网络限制。

更稳妥回答：

```text
不建议用绕过作为常规方案，应优先使用公开 API。
```

如果是明文 HTTP：

```xml
android:usesCleartextTraffic="true"
```

或 network security config。

如果是隐藏 API：

- 反射受限。
- 插件化/Hook 方案兼容性变差。
- 应优先迁移公开 API。

## 18. OkHttp、Retrofit 原理

简述：

```text
OkHttp 负责真正 HTTP 请求，核心是拦截器责任链；
Retrofit 负责把接口方法转换成 HTTP 请求，底层通常交给 OkHttp 执行。
```

Retrofit 关键：

- 动态代理创建接口实现。
- 注解解析请求方法、路径、参数。
- Converter 转换请求/响应。
- CallAdapter 适配 RxJava/协程等。

## 19. 应用更新如何做

考虑：

- 版本检测。
- 灰度范围。
- 强制/非强制更新。
- 下载 APK。
- 安装权限。
- 差分更新。
- 回滚策略。
- 渠道差异。

Android 8.0 后安装未知来源权限按应用授权。

## 20. Kotlin、Flutter 理解

Kotlin：

- 空安全。
- 协程。
- 扩展函数。
- 数据类。
- 与 Java 互操作。

Flutter：

- 跨平台 UI 框架。
- Dart 语言。
- 自绘渲染。
- 热重载开发效率高。
- 与 Native 通过 Platform Channel 通信。

## 21. 热修复原理

常见方向：

- 类加载方案：dex 插入到 classloader 前面。
- Native 替换。
- 资源替换。
- 方法替换/Hook。

难点：

- Android 版本兼容。
- 补丁安全校验。
- 冷启动生效/即时生效。
- 混淆和签名。

面试表达：

```text
热修复核心是让修复后的代码或资源优先于原有内容被加载。类修复常见思路是把补丁 dex 插到 ClassLoader 的 dexElements 前面。
```

## 22. NDK

NDK 是 Android Native Development Kit。

用于 C/C++ 开发。

场景：

- 音视频。
- 图像处理。
- 加密。
- 游戏引擎。
- 复用已有 C/C++ 库。

注意：

- JNI 边界成本。
- so 体积和 ABI。
- native crash 定位。
- 内存安全。

## 23. Kotlin / Java 代码对照

### 23.1 弱引用观察对象是否回收

Kotlin：

```kotlin
val ref = WeakReference(activity)
activity.finish()
System.gc()
val recycled = ref.get() == null
```

Java：

```java
WeakReference<Activity> ref = new WeakReference<>(activity);
activity.finish();
System.gc();
boolean recycled = ref.get() == null;
```

### 23.2 View 动画：属性动画

Kotlin：

```kotlin
view.animate()
    .alpha(0f)
    .translationY(100f)
    .setDuration(300)
    .start()
```

Java：

```java
view.animate()
        .alpha(0f)
        .translationY(100f)
        .setDuration(300)
        .start();
```

### 23.3 路由注解示意

Kotlin：

```kotlin
@Route(path = "/order/detail")
class OrderDetailActivity : AppCompatActivity()
```

Java：

```java
@Route(path = "/order/detail")
public class OrderDetailActivity extends AppCompatActivity {
}
```
