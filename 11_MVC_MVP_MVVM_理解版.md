# 11 MVC、MVP、MVVM 理解版

> 对应 PDF：第 49 页开始，`mvc&mvp&mvvm` 章节。
>
> 架构题不要背定义，面试官更想听你是否理解：页面代码为什么会变乱，如何拆职责，拆完后有什么代价。

## 0. 架构模式解决什么问题

Android 页面复杂后，`Activity/Fragment` 很容易变成：

```text
初始化 View
处理点击
调接口
处理数据
操作数据库
控制 Loading
处理错误
做权限
写埋点
```

最后变成“上帝类”。

MVC、MVP、MVVM 都是在解决同一个问题：

```text
把 UI 展示、业务逻辑、数据获取拆开，让代码更容易维护和测试。
```

但没有一种模式是免费的。拆得越细，类和接口越多；抽象越多，理解成本越高。

## 1. MVC 及优缺点

### 1.1 MVC 是什么

MVC：

```text
Model：数据和业务
View：界面显示
Controller：控制逻辑
```

在 Android 早期项目里，常见映射是：

```text
XML 布局：View
数据类 / Repository / DB / 网络：Model
Activity / Fragment：Controller
```

问题是，Android 的 `Activity` 不只是 Controller，它还天然持有 View 生命周期和 UI 操作能力。

所以实际项目里常变成：

```text
Activity = Controller + 部分 View + 部分业务逻辑
```

这也是 MVC 在 Android 里容易失控的原因。

### 1.2 MVC 优点

- 简单直接。
- 类少，上手快。
- 小页面开发效率高。

### 1.3 MVC 缺点

- Activity/Fragment 容易膨胀。
- UI 逻辑和业务逻辑混在一起。
- 单元测试困难。
- 页面复杂后维护成本高。

面试表达：

```text
Android 里的 MVC 很容易让 Activity 变得臃肿，因为 Activity 既要处理生命周期，又要操作 View，还会承接 Controller 的逻辑。小页面可以接受，但复杂页面维护性会下降。
```

## 2. MVP 及优缺点

### 2.1 MVP 是什么

MVP：

```text
Model：数据层
View：界面接口
Presenter：业务逻辑和中转
```

Android 中一般：

```text
Activity/Fragment 实现 View 接口
Presenter 持有 View 接口
Presenter 调 Model 获取数据
Presenter 再调用 View 更新 UI
```

例如：

```kotlin
interface LoginContract {
    interface View {
        fun showLoading()
        fun hideLoading()
        fun showLoginSuccess()
        fun showError(message: String)
    }

    interface Presenter {
        fun login(username: String, password: String)
        fun detach()
    }
}
```

### 2.2 MVP 的价值

MVP 把业务逻辑从 Activity 拆到 Presenter：

```text
Activity 负责显示
Presenter 负责逻辑
Model 负责数据
```

这样 `Activity` 会轻很多。

### 2.3 MVP 优点

- UI 和业务逻辑分离。
- Presenter 可以单元测试。
- View 接口明确，页面能力清晰。
- 比 MVC 更适合复杂页面。

### 2.4 MVP 缺点

- 接口多，模板代码多。
- Presenter 持有 View，生命周期处理不好会泄漏 Activity。
- View 和 Presenter 仍然强绑定。
- 页面状态多时，接口回调会变得零散。

### 2.5 MVP 如何避免内存泄漏

Presenter 持有的是 View 接口，而实现通常是 Activity/Fragment。

如果请求未结束，Activity 已销毁：

```text
Presenter -> View(Activity)
```

就可能导致 Activity 无法回收。

解决：

```kotlin
override fun onDestroy() {
    presenter.detach()
    super.onDestroy()
}
```

Presenter 中：

```kotlin
private var view: LoginContract.View? = null

fun detach() {
    view = null
    job?.cancel()
}
```

面试表达：

```text
MVP 要在页面销毁时解除 Presenter 对 View 的引用，同时取消网络请求或异步任务，避免异步回调回来后操作已销毁的页面。
```

## 3. MVVM 及优缺点

### 3.1 MVVM 是什么

MVVM：

```text
Model：数据层
View：界面
ViewModel：持有 UI 状态和业务逻辑
```

在 Android Jetpack 中：

```text
Activity/Fragment 观察 ViewModel 暴露的状态
ViewModel 调 Repository 获取数据
Repository 负责网络、数据库、缓存
```

现代写法常见：

```kotlin
data class LoginUiState(
    val loading: Boolean = false,
    val success: Boolean = false,
    val error: String? = null
)

class LoginViewModel : ViewModel() {
    private val _uiState = MutableStateFlow(LoginUiState())
    val uiState: StateFlow<LoginUiState> = _uiState
}
```

页面只负责收集和渲染：

```kotlin
repeatOnLifecycle(Lifecycle.State.STARTED) {
    viewModel.uiState.collect { state ->
        render(state)
    }
}
```

### 3.2 MVVM 优点

- ViewModel 不直接持有 View，泄漏风险更低。
- 配置变更时 ViewModel 可以保留状态。
- UI 状态集中，页面渲染更清晰。
- 适合配合 LiveData、StateFlow、DataBinding、Compose。
- 单元测试比 Activity/Fragment 容易。

### 3.3 MVVM 缺点

- 状态设计不好会变成一堆 LiveData/Flow。
- 事件处理容易出问题，例如 Toast、导航、弹窗这类一次性事件。
- ViewModel 过重也会变成新的“上帝类”。
- 对响应式状态流理解要求更高。

### 3.4 面试表达

```text
MVVM 的核心是让 View 观察 ViewModel 的状态变化，ViewModel 不直接操作 View。

Activity/Fragment 只负责收集状态并渲染 UI，业务逻辑和数据请求放在 ViewModel/Repository。

相比 MVP，MVVM 减少了 Presenter 和 View 的直接互相调用，也能通过 ViewModel 更好地应对配置变更。
```

## 4. MVC 和 MVP 区别

关键区别：

```text
MVC 中 View 和 Model 可能直接关联，Controller 在 Android 中常由 Activity 承担；
MVP 中 View 和 Model 不直接交互，Presenter 作为中间层协调。
```

在 Android 中：

```text
MVC：Activity 容易变胖。
MVP：Presenter 承接逻辑，Activity 只实现 View 接口。
```

一句话：

```text
MVP 比 MVC 更强调 View 和 Model 解耦，但代价是接口和模板代码更多。
```

## 5. MVP 如何管理 Presenter 生命周期，何时取消网络请求

Presenter 生命周期应该跟页面生命周期绑定。

常见做法：

- `onCreate/onViewCreated` 创建 Presenter。
- `onStart/onResume` 开始需要页面可见的任务。
- `onPause/onStop` 暂停页面不可见时不需要的任务。
- `onDestroy/onDestroyView` detach View，取消请求。

何时取消请求取决于业务：

```text
页面销毁后结果无意义：取消。
请求结果需要缓存或跨页面共享：交给 Repository/ViewModel，不一定取消底层请求。
```

例如登录页销毁：

```text
登录回调不应该再操作旧 Activity，应该取消或至少 detach View 后忽略回调。
```

## 6. 两年经验推荐回答方式

```text
我理解架构模式主要是为了解决 Activity/Fragment 职责过重的问题。

MVC 简单，但 Android 中 Activity 很容易同时承担 View 和 Controller，复杂页面会臃肿。

MVP 把逻辑放到 Presenter，Activity 实现 View 接口，测试性更好，但接口多，Presenter 持有 View 时要注意生命周期和内存泄漏。

MVVM 更符合现在 Jetpack 的写法，ViewModel 持有 UI 状态，页面观察状态并渲染。它减少了 View 和逻辑层的直接耦合，也能处理配置变更。

项目里我更倾向 MVVM + Repository + StateFlow，把页面状态定义成 UiState，Activity/Fragment 只负责渲染。
```

## 7. Kotlin / Java 代码对照

### 7.1 MVP Contract

Kotlin：

```kotlin
interface LoginContract {
    interface View {
        fun showLoading()
        fun hideLoading()
        fun showLoginSuccess()
        fun showError(message: String)
    }

    interface Presenter {
        fun login(username: String, password: String)
        fun detach()
    }
}
```

Java：

```java
public interface LoginContract {
    interface View {
        void showLoading();
        void hideLoading();
        void showLoginSuccess();
        void showError(String message);
    }

    interface Presenter {
        void login(String username, String password);
        void detach();
    }
}
```

### 7.2 Presenter 解除 View 引用

Kotlin：

```kotlin
class LoginPresenter(
    private var view: LoginContract.View?
) : LoginContract.Presenter {

    override fun detach() {
        view = null
    }
}
```

Java：

```java
public class LoginPresenter implements LoginContract.Presenter {
    private LoginContract.View view;

    public LoginPresenter(LoginContract.View view) {
        this.view = view;
    }

    @Override
    public void detach() {
        view = null;
    }
}
```

### 7.3 MVVM UiState

Kotlin：

```kotlin
data class LoginUiState(
    val loading: Boolean = false,
    val success: Boolean = false,
    val error: String? = null
)
```

Java：

```java
public class LoginUiState {
    public final boolean loading;
    public final boolean success;
    public final String error;

    public LoginUiState(boolean loading, boolean success, String error) {
        this.loading = loading;
        this.success = success;
        this.error = error;
    }
}
```
