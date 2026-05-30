# ViewPager & Fragment 理解版

> 来源范围：`2021初中级Android开发社招面试解答.pdf` 中 “Viewpager&Fragment” 章节。
>
> 这一章不要当成 API 清单背。它真正想考的是：`Fragment` 在页面切换、宿主重建、懒加载、参数恢复、嵌套使用时，生命周期和状态到底怎么变化。

## 0. 先建立整体画面

`ViewPager + Fragment` 常见于这类页面：

- 首页底部 Tab，每个 Tab 是一个 `Fragment`
- 顶部分类页，例如“推荐 / 热门 / 关注”
- 详情页中的多 Tab，例如“商品 / 评价 / 详情”
- 引导页、图片预览页、可左右滑动的页面容器

它表面上只是“左右滑动几个页面”，但背后有几个关键问题：

1. 页面很多时，所有 `Fragment` 都创建出来会不会很耗内存？
2. 一个页面滑走后，`Fragment` 是销毁了，还是只是不可见？
3. `Activity` 重建后，`Fragment` 的字段值还在不在？
4. 相邻页面会不会提前执行 `onResume()`？
5. 如何只在用户真正看到页面时加载数据？
6. 两个 `Fragment` 之间怎么传数据才不容易耦合？
7. `ViewPager2` 和旧 `ViewPager` 到底差在哪里？

这几个问题串起来，就是这一章的主线。

---

## 1. Fragment 生命周期 & 结合 Activity 生命周期

### 1.1 Fragment 为什么有两套生命周期？

理解 `Fragment` 最关键的一点：

```text
Fragment 本身有生命周期；
Fragment 的 View 也有生命周期。
```

这和 `Activity` 不太一样。`Activity` 通常可以粗略理解为“页面对象和页面 View 一起活着”。但 `Fragment` 不是，它可能出现：

```text
Fragment 实例还在
但是 Fragment 的 View 已经销毁
```

这就是很多 `Fragment` 相关 bug 的来源。

典型生命周期：

```text
onAttach()
onCreate()
onCreateView()
onViewCreated()
onStart()
onResume()
onPause()
onStop()
onDestroyView()
onDestroy()
onDetach()
```

可以分成三段理解。

### 1.2 第一段：Fragment 和 Activity 建立关系

```text
onAttach()
onCreate()
```

`onAttach()` 表示 `Fragment` 已经和宿主 `Activity` 建立关系。

这时候可以拿到 `Context`，但不建议在这里做太多 UI 操作，因为 `Fragment` 的 View 还没创建。

`onCreate()` 表示 `Fragment` 实例正在创建。

适合做：

- 初始化非 View 相关对象
- 读取 `arguments`
- 初始化 ViewModel
- 准备数据结构

不适合做：

- 操作控件
- 使用 `binding.xxx`
- 获取 View 宽高

因为这时候还没有 `onCreateView()`。

### 1.3 第二段：Fragment 的 View 创建和显示

```text
onCreateView()
onViewCreated()
onStart()
onResume()
```

`onCreateView()` 用来创建布局 View。

以前 Java 写法里常见：

```java
@Override
public View onCreateView(
        LayoutInflater inflater,
        ViewGroup container,
        Bundle savedInstanceState
) {
    return inflater.inflate(R.layout.fragment_home, container, false);
}
```

现在用 ViewBinding 时常见：

```kotlin
private var _binding: FragmentHomeBinding? = null
private val binding get() = _binding!!

override fun onCreateView(
    inflater: LayoutInflater,
    container: ViewGroup?,
    savedInstanceState: Bundle?
): View {
    _binding = FragmentHomeBinding.inflate(inflater, container, false)
    return binding.root
}
```

`onViewCreated()` 表示 View 已经创建好了，适合做：

- 设置 RecyclerView Adapter
- 设置点击事件
- 收集 Flow / LiveData
- 初始化 UI 状态

`onStart()` 表示页面可见。

`onResume()` 表示页面进入前台、可交互。

但注意，在旧 `ViewPager` + 旧 Adapter 的场景下，**不可见的相邻 Fragment 也可能走到 `onResume()`**。所以不能简单认为：

```text
onResume == 用户真正看到了这个 Fragment
```

这也是后面“懒加载”问题的来源。

### 1.4 第三段：Fragment View 销毁和实例销毁

```text
onPause()
onStop()
onDestroyView()
onDestroy()
onDetach()
```

这里最重要的是 `onDestroyView()`。

`onDestroyView()` 表示：

```text
Fragment 的 View 层级被销毁了
但 Fragment 实例不一定销毁
```

比如 `ViewPager` 缓存页面时，可能会销毁页面 View，但保留 `Fragment` 实例。之后用户滑回来，再重新执行 `onCreateView()` 创建 View。

所以 ViewBinding 必须在 `onDestroyView()` 里释放：

```kotlin
override fun onDestroyView() {
    super.onDestroyView()
    _binding = null
}
```

如果不释放，可能出现：

```text
Fragment 持有旧 View
旧 View 持有 Activity Context
Activity 无法释放
最终导致内存泄漏
```

### 1.5 Activity 和 Fragment 生命周期如何联动？

`Fragment` 依附于 `Activity`。宿主 `Activity` 的生命周期变化，会影响它管理的 `Fragment`。

比如 `Activity` 创建时添加 `Fragment`：

```text
Activity.onCreate()
  Fragment.onAttach()
  Fragment.onCreate()
  Fragment.onCreateView()
  Fragment.onViewCreated()

Activity.onStart()
  Fragment.onStart()

Activity.onResume()
  Fragment.onResume()
```

当 `Activity` 进入后台：

```text
Fragment.onPause()
Activity.onPause()

Fragment.onStop()
Activity.onStop()
```

当 `Activity` 销毁：

```text
Fragment.onPause()
Fragment.onStop()
Fragment.onDestroyView()
Fragment.onDestroy()
Fragment.onDetach()
Activity.onDestroy()
```

实际顺序会受具体版本、事务提交时机、FragmentManager 状态影响，面试不需要把每一步顺序背得像源码日志一样死，重点是理解：

```text
Activity 是宿主；
Fragment 生命周期不能超过宿主；
Fragment View 生命周期短于 Fragment 实例生命周期。
```

### 1.6 面试回答版

可以这样答：

```text
Fragment 的生命周期可以分成实例生命周期和 View 生命周期。

实例生命周期从 onAttach、onCreate 开始，到 onDestroy、onDetach 结束；
View 生命周期从 onCreateView、onViewCreated 开始，到 onDestroyView 结束。

Fragment 依附于 Activity，所以 Activity 的 onStart、onResume、onPause、onStop 等状态变化会同步影响它管理的 Fragment。

开发中最需要注意的是 onDestroyView。因为 Fragment 实例可能还在，但 View 已经销毁，所以 ViewBinding、Adapter 中持有的 View 引用要在 onDestroyView 里释放，否则容易内存泄漏。
```

### 1.7 容易被追问

**问题：为什么 Fragment 有 `onDestroyView()`，Activity 没有类似方法？**

因为 `Fragment` 的 View 可以被单独销毁和重建，而 `Fragment` 实例还可以被 `FragmentManager` 保留。`Activity` 的页面结构通常和 `Activity` 本身生命周期绑定得更紧。

**问题：ViewPager 中 Fragment 滑走后一定会 onDestroy 吗？**

不一定。取决于 Adapter、缓存策略和页面距离。可能只是 `onPause/onStop`，也可能到 `onDestroyView`，不一定到 `onDestroy`。

**问题：Fragment 里为什么容易内存泄漏？**

因为 `Fragment` 实例可能比它的 View 活得更久，如果在字段里长期持有 View、Binding、Adapter、Context，就可能让已经销毁的 View 树无法回收。

---

## 2. Activity 和 Fragment 如何通信？Fragment 之间如何通信？

### 2.1 先分清两类数据

通信之前先问一句：

```text
这是初始化参数，还是运行中状态？
```

这两种数据不应该用同一种方式处理。

初始化参数：

```text
打开页面时就确定，例如 userId、articleId、tabType
```

适合：

```text
Fragment.setArguments(Bundle)
Navigation arguments
```

运行中状态：

```text
页面加载后的数据、选中状态、筛选条件、用户操作结果
```

适合：

```text
共享 ViewModel
Fragment Result API
接口回调
```

不要把所有东西都塞进 `arguments`，它更适合“创建 Fragment 时所需的参数”。

### 2.2 Activity 向 Fragment 传数据

#### 方式一：setArguments

经典写法：

```kotlin
class UserFragment : Fragment() {

    companion object {
        private const val KEY_USER_ID = "user_id"

        fun newInstance(userId: String): UserFragment {
            return UserFragment().apply {
                arguments = bundleOf(KEY_USER_ID to userId)
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val userId = requireArguments().getString(KEY_USER_ID)
    }
}
```

它适合传：

- id
- type
- 页面模式
- 简单配置

不适合传：

- 大对象
- View
- Callback
- Repository
- 网络返回的大列表

#### 方式二：Activity 找到 Fragment 后调用方法

```kotlin
val fragment = supportFragmentManager.findFragmentByTag("home") as? HomeFragment
fragment?.refresh()
```

这种方式简单直接，但耦合较高。适合很小的场景，不适合复杂页面大量使用。

#### 方式三：共享 ViewModel

```kotlin
class SharedViewModel : ViewModel() {
    private val _keyword = MutableStateFlow("")
    val keyword: StateFlow<String> = _keyword

    fun updateKeyword(value: String) {
        _keyword.value = value
    }
}
```

Activity 和 Fragment 使用同一个作用域：

```kotlin
private val viewModel: SharedViewModel by activityViewModels()
```

适合：

- Activity 和多个 Fragment 共享页面状态
- 多个 Tab 之间共享筛选条件
- 一个页面操作影响另一个页面刷新

### 2.3 Fragment 向 Activity 通信

#### 方式一：接口回调

这是传统写法：

```kotlin
interface OnUserSelectedListener {
    fun onUserSelected(userId: String)
}
```

Fragment 中：

```kotlin
private var listener: OnUserSelectedListener? = null

override fun onAttach(context: Context) {
    super.onAttach(context)
    listener = context as? OnUserSelectedListener
}

override fun onDetach() {
    super.onDetach()
    listener = null
}
```

优点：

- 简单
- 调用链清楚

缺点：

- Fragment 知道 Activity 必须实现某个接口
- 页面复杂后回调会变多
- 维护成本变高

#### 方式二：共享 ViewModel

Fragment 更新 ViewModel，Activity 观察状态。

这种方式更适合现代 Android 项目，因为它把通信变成状态流转，而不是互相调用。

### 2.4 Fragment 之间通信

不要让两个 Fragment 直接互相持有引用。

比如这种写法不太推荐：

```kotlin
val detailFragment = activity
    ?.supportFragmentManager
    ?.findFragmentByTag("detail") as? DetailFragment

detailFragment?.update(data)
```

它的问题是：

- Fragment 之间耦合
- tag 容易写错
- 生命周期不好控制
- 目标 Fragment 可能还没创建，也可能 View 已经销毁

更推荐这几种。

#### 方式一：共享 ViewModel

两个 Fragment 共享同一个 Activity 作用域 ViewModel：

```kotlin
private val viewModel: SharedViewModel by activityViewModels()
```

Fragment A：

```kotlin
viewModel.selectUser(user)
```

Fragment B：

```kotlin
lifecycleScope.launch {
    repeatOnLifecycle(Lifecycle.State.STARTED) {
        viewModel.selectedUser.collect { user ->
            render(user)
        }
    }
}
```

适合：

- Tab 之间共享状态
- 列表页和筛选面板通信
- 父子页面共享选中项

#### 方式二：Fragment Result API

适合“一次性结果回传”。

比如选择城市页把结果传回上一个 Fragment。

接收方：

```kotlin
parentFragmentManager.setFragmentResultListener(
    "city_result",
    viewLifecycleOwner
) { _, bundle ->
    val city = bundle.getString("city")
}
```

发送方：

```kotlin
parentFragmentManager.setFragmentResult(
    "city_result",
    bundleOf("city" to "Shanghai")
)
```

它比 EventBus 更明确：

- 谁发
- 谁收
- key 是什么
- 生命周期跟谁绑定

#### 方式三：Navigation 组件

如果项目用了 Jetpack Navigation，可以通过 `Safe Args` 或 `SavedStateHandle` 传递数据。

这类问题面试时不用讲太多 API，重点说：

```text
现代项目里倾向用共享 ViewModel 或 Fragment Result API，
减少 Fragment 之间直接引用。
```

### 2.5 EventBus 怎么看？

PDF 里提到了 `EventBus`。

它确实能通信，但面试时不要把它放在首选。

因为 EventBus 的问题是：

- 发送方和接收方关系不明显
- 事件多了以后难维护
- 生命周期处理不好容易重复接收或泄漏
- 调试链路不直观

更好的表达是：

```text
以前项目可能会用 EventBus 做跨页面事件通知，但现在我会优先考虑共享 ViewModel、Fragment Result API 或 Navigation 的参数传递。只有全局、低频、确实需要解耦的事件，才谨慎使用事件总线。
```

### 2.6 面试回答版

```text
Activity 和 Fragment 通信要先区分是初始化参数还是运行中状态。

如果是初始化参数，例如 userId、type，一般用 setArguments 或 Navigation arguments；
如果是运行中状态共享，现代项目更推荐共享 ViewModel；
如果是 Fragment 给上一个 Fragment 返回一次性结果，可以用 Fragment Result API；
传统方式还可以用接口回调，但耦合会稍高。

Fragment 之间不建议直接互相持有引用，因为生命周期和创建时机不好控制，容易空指针或状态错乱。
```

---

## 3. 为什么使用 Fragment.setArguments(Bundle) 传递参数？

### 3.1 先看错误写法

很多人刚开始会这样写：

```kotlin
class UserFragment(private val userId: String) : Fragment() {
}
```

或者：

```kotlin
val fragment = UserFragment()
fragment.userId = "1001"
```

看起来很方便，但问题在于：

```text
Fragment 可能被系统销毁后自动重建。
```

比如：

- 横竖屏切换
- 系统回收后台进程
- 深色模式切换
- 语言切换
- Activity 因配置变化重建

系统重建 Fragment 时，并不知道你那个带参数构造函数该传什么。

FragmentManager 更倾向于通过：

```text
空构造方法 + 保存的 arguments
```

来恢复 `Fragment`。

### 3.2 setArguments 为什么能恢复？

`arguments` 是 `Fragment` 状态的一部分，会被 `FragmentManager` 保存。

当 `Activity` 重建时：

```text
旧 Fragment 实例没了
FragmentManager 根据类名重新创建 Fragment
再把原来的 arguments 恢复回去
```

所以：

```kotlin
arguments = bundleOf("user_id" to userId)
```

比：

```kotlin
fragment.userId = userId
```

更可靠。

### 3.3 字段值为什么会丢？

假设你这样写：

```kotlin
class DetailFragment : Fragment() {
    var articleId: String? = null
}
```

创建时：

```kotlin
val fragment = DetailFragment()
fragment.articleId = "A001"
```

正常情况下没问题。

但发生重建后：

```text
系统创建了一个新的 DetailFragment
articleId 字段回到默认值 null
```

因为字段只是内存里的普通变量，系统不会自动知道它应该恢复成 `"A001"`。

而 `arguments` 会进入 Fragment 的保存恢复流程，所以更安全。

### 3.4 setArguments 使用注意点

第一，尽量在 Fragment 添加到 FragmentManager 之前设置。

```kotlin
val fragment = DetailFragment.newInstance("A001")
supportFragmentManager.beginTransaction()
    .replace(R.id.container, fragment)
    .commit()
```

第二，不要传超大对象。

`Bundle` 适合传轻量数据：

- String
- Int
- Boolean
- Parcelable 小对象

不适合传：

- Bitmap
- 大 List
- 网络返回的大对象
- 数据库实体集合

大数据应该传 id，然后在 Fragment 内通过 ViewModel / Repository 加载。

第三，`arguments` 适合初始化参数，不适合频繁变化的 UI 状态。

比如：

```text
userId：适合 arguments
当前点赞数：更适合 ViewModel 状态
搜索框实时输入：更适合 ViewModel / SavedStateHandle
```

### 3.5 面试回答版

```text
推荐使用 Fragment.setArguments(Bundle) 传参，是因为 Fragment 可能会因为配置变更或进程回收被系统销毁并重建。

重建时 FragmentManager 通常通过空构造方法重新创建 Fragment，普通字段值会丢失，而 arguments 会作为 Fragment 状态被保存和恢复。

所以初始化参数应该放到 arguments 里，比如 id、type、页面模式。对于运行中变化的数据，更适合放到 ViewModel 或 SavedStateHandle 中。
```

---

## 4. FragmentPagerAdapter 和 FragmentStatePagerAdapter 区别及使用场景

> 注意：这两个是旧 `ViewPager` 体系里的 Adapter。现代新项目更推荐 `ViewPager2 + FragmentStateAdapter`。

### 4.1 先理解它们共同解决什么问题

`ViewPager` 本身只负责“左右滑动页面”，但页面内容从哪里来，需要 Adapter 提供。

如果每一页是普通 View，可以用普通 `PagerAdapter`。

如果每一页是 Fragment，就会用到：

```text
FragmentPagerAdapter
FragmentStatePagerAdapter
```

它们的核心差异是：

```text
页面不可见后，Fragment 实例保不保留？
```

### 4.2 FragmentPagerAdapter：保留 Fragment 实例

`FragmentPagerAdapter` 更偏向“缓存所有访问过的 Fragment 实例”。

页面离开屏幕后，它通常不会真正销毁 Fragment 实例，而是可能销毁 View：

```text
可能执行 onDestroyView
通常不执行 onDestroy
```

可以理解成：

```text
Fragment 这个人还在，只是把他的桌子收起来了。
```

优点：

- 页面切回来比较快
- Fragment 状态更容易保留
- 适合少量固定页面

缺点：

- 页面多时内存压力大
- 每个访问过的 Fragment 实例都可能被 FragmentManager 持有

适合场景：

```text
首页 3 到 5 个固定 Tab
分类少且固定
页面状态希望保留
```

### 4.3 FragmentStatePagerAdapter：销毁 Fragment 实例，只保存状态

`FragmentStatePagerAdapter` 更偏向“页面不可见较久后，Fragment 可以被移除，只保存必要状态”。

页面离开缓存范围后，可能执行：

```text
onDestroyView
onDestroy
```

可以理解成：

```text
Fragment 这个人离开了，但留下了一份档案；以后回来再根据档案恢复。
```

优点：

- 页面很多时更省内存
- 适合动态、大量页面

缺点：

- 页面切回来可能需要重新创建 Fragment
- 如果状态保存做得不好，容易丢状态

适合场景：

```text
新闻频道很多
图片预览很多页
动态生成页面
页面内容占内存较大
```

### 4.4 对比表

| 对比点 | FragmentPagerAdapter | FragmentStatePagerAdapter |
|---|---|---|
| Fragment 实例 | 倾向保留 | 离开较远后可销毁 |
| 内存占用 | 页面多时较高 | 相对更低 |
| 状态恢复 | 实例还在，恢复快 | 依赖保存状态 |
| 适合场景 | 少量固定页面 | 大量动态页面 |
| 生命周期 | 常见到 `onDestroyView` | 可能到 `onDestroy` |

### 4.5 `offscreenPageLimit` 会影响什么？

`ViewPager` 会缓存当前页左右相邻页面。

比如当前在第 2 页，默认可能会保留：

```text
第 1 页、第 2 页、第 3 页
```

`offscreenPageLimit` 可以控制离屏缓存数量。

如果设置得很大：

```kotlin
viewPager.offscreenPageLimit = 5
```

好处：

- 切换更流畅
- 页面不容易反复创建

坏处：

- 首次加载压力变大
- 内存占用变高
- 多个页面可能提前请求数据

所以不要为了“避免重建”无脑调大。

### 4.6 现代项目怎么回答？

现在官方更推荐迁移到：

```text
ViewPager2 + FragmentStateAdapter
```

所以面试可以这么说：

```text
如果是老项目 ViewPager，我会根据页面数量选择 FragmentPagerAdapter 或 FragmentStatePagerAdapter。
少量固定页面可以用 FragmentPagerAdapter，页面多或动态页面用 FragmentStatePagerAdapter。

但新项目我会优先选择 ViewPager2，它使用 FragmentStateAdapter，底层基于 RecyclerView，扩展性和维护状态更好。
```

---

## 5. Fragment 懒加载

### 5.1 懒加载到底解决什么问题？

在 `ViewPager + Fragment` 中，页面通常会被预加载。

比如当前显示第 2 页，`ViewPager` 可能提前创建第 1 页和第 3 页。

这能提升滑动流畅度，但也带来问题：

```text
用户还没看到第 3 页
第 3 页已经请求接口、加载图片、初始化播放器
```

如果页面多、接口重，就会导致：

- 首屏变慢
- 网络请求浪费
- 多个页面同时加载，卡顿
- 用户没看过的页面也产生埋点或业务副作用

懒加载就是为了解决：

```text
只有当 Fragment 真正对用户可见时，才加载核心数据。
```

### 5.2 旧方案：setUserVisibleHint

旧 `ViewPager` 时代常见：

```kotlin
override fun setUserVisibleHint(isVisibleToUser: Boolean) {
    super.setUserVisibleHint(isVisibleToUser)
    if (isVisibleToUser) {
        loadData()
    }
}
```

但这个方案有问题。

第一，它可能早于 `onCreateView()` 调用。

也就是说：

```text
Fragment 被标记为可见
但 View 还没创建
binding 还是 null
```

所以老代码里经常要维护两个标记：

```text
isViewCreated
isVisibleToUser
```

只有两个都为 true 才加载：

```kotlin
private var isViewCreated = false
private var hasLoaded = false

override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
    isViewCreated = true
    tryLoad()
}

override fun setUserVisibleHint(isVisibleToUser: Boolean) {
    super.setUserVisibleHint(isVisibleToUser)
    tryLoad()
}

private fun tryLoad() {
    if (userVisibleHint && isViewCreated && !hasLoaded) {
        hasLoaded = true
        loadData()
    }
}
```

第二，不可见 Fragment 也可能走到 `onResume()`。

旧 Adapter 下，ViewPager 会预加载相邻页面，相邻页面生命周期可能已经走到 `onResume()`，但用户并没有真正看到它。

所以老方案里不能只靠 `onResume()` 判断是否可见。

### 5.3 add/show/hide 场景：onHiddenChanged

如果不是 `ViewPager`，而是手动：

```kotlin
add(fragment)
show(fragment)
hide(fragment)
```

那么可以用：

```kotlin
override fun onHiddenChanged(hidden: Boolean) {
    super.onHiddenChanged(hidden)
    if (!hidden) {
        loadData()
    }
}
```

注意：

```text
onHiddenChanged 只适合 show/hide 这种隐藏显示模式。
它不是 ViewPager 懒加载的通用方案。
```

### 5.4 AndroidX 后：BEHAVIOR_RESUME_ONLY_CURRENT_FRAGMENT

AndroidX 的旧 Adapter 增加过一个 behavior 参数：

```java
BEHAVIOR_RESUME_ONLY_CURRENT_FRAGMENT
```

它的意思是：

```text
只有当前真正选中的 Fragment 处于 RESUMED；
其他不可见 Fragment 最多处于 STARTED。
```

这样就更符合直觉：

```text
onResume 更接近“用户正在看这个页面”
```

因此在这种模式下，可以把懒加载逻辑放到 `onResume()`，或者结合生命周期收集数据。

### 5.5 更现代的懒加载思路

现在更推荐的思路不是写一堆 `isVisibleToUser` 标记，而是：

```text
用生命周期控制数据收集；
用 ViewModel 缓存数据；
让页面进入合适生命周期时再触发加载。
```

比如：

```kotlin
override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
    viewLifecycleOwner.lifecycleScope.launch {
        viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
            viewModel.uiState.collect { state ->
                render(state)
            }
        }
    }
}
```

如果是“只加载一次”：

```kotlin
override fun onResume() {
    super.onResume()
    viewModel.loadIfNeeded()
}
```

ViewModel 中保证幂等：

```kotlin
fun loadIfNeeded() {
    if (hasLoaded) return
    hasLoaded = true
    loadData()
}
```

这样即使 `onResume()` 多次调用，也不会重复请求。

### 5.6 懒加载容易踩的坑

**坑 1：把懒加载写成永远只加载一次**

有些页面确实只需要首次加载，但有些页面需要每次可见时刷新。

比如：

- 首页推荐：可能需要定期刷新
- 订单列表：返回时可能需要刷新
- 消息列表：每次进入可能检查新消息

所以要区分：

```text
首次懒加载
每次可见刷新
```

**坑 2：页面不可见时继续收集 Flow**

如果在 `onViewCreated` 里直接：

```kotlin
lifecycleScope.launch {
    viewModel.state.collect { render(it) }
}
```

可能导致页面不可见时仍然收集。

更推荐：

```kotlin
repeatOnLifecycle(Lifecycle.State.STARTED)
```

**坑 3：请求和 View 生命周期绑定错**

如果请求结果回来时 View 已经销毁，再去操作 binding，就可能崩溃。

所以渲染 UI 时尽量绑定 `viewLifecycleOwner`，不要绑定 Fragment 自身生命周期。

### 5.7 面试回答版

```text
ViewPager 会预加载相邻 Fragment，这能提升滑动流畅度，但会导致用户还没看到页面时，页面就提前请求数据。

懒加载的核心是：Fragment 的 View 创建完成，并且 Fragment 对用户真正可见时，再加载核心数据。

旧 ViewPager 常用 setUserVisibleHint，但它可能早于 onCreateView 调用，所以要同时判断 View 是否创建和是否可见。
add/show/hide 模式下可以用 onHiddenChanged。

AndroidX 后可以使用 BEHAVIOR_RESUME_ONLY_CURRENT_FRAGMENT，让只有当前页处于 RESUMED，其他页限制在 STARTED，这样可以在 onResume 或生命周期感知逻辑里做加载。

现代项目里，我更倾向通过 ViewModel 缓存数据，配合 repeatOnLifecycle 控制收集，避免不可见页面继续做 UI 渲染或重复请求。
```

---

## 6. ViewPager2 与 ViewPager 区别

### 6.1 先说结论

`ViewPager2` 不是简单的 `ViewPager` 升级版，它的底层实现换了。

```text
ViewPager：基于自定义 ViewGroup + PagerAdapter
ViewPager2：基于 RecyclerView
```

所以 `ViewPager2` 拥有很多 `RecyclerView` 的能力。

### 6.2 Adapter 不同

旧 `ViewPager`：

```text
PagerAdapter
FragmentPagerAdapter
FragmentStatePagerAdapter
```

`ViewPager2`：

```text
RecyclerView.Adapter
FragmentStateAdapter
```

如果页面是普通 View，可以用 `RecyclerView.Adapter`。

如果页面是 Fragment，用：

```kotlin
class HomePagerAdapter(fragment: Fragment) : FragmentStateAdapter(fragment) {
    override fun getItemCount(): Int = 3

    override fun createFragment(position: Int): Fragment {
        return when (position) {
            0 -> RecommendFragment()
            1 -> FollowFragment()
            else -> MineFragment()
        }
    }
}
```

### 6.3 支持竖向滑动

旧 `ViewPager` 主要是横向滑动。

`ViewPager2` 可以设置方向：

```kotlin
viewPager2.orientation = ViewPager2.ORIENTATION_VERTICAL
```

适合：

- 短视频上下滑
- 竖向图片预览
- 垂直翻页阅读

### 6.4 支持关闭用户滑动

```kotlin
viewPager2.isUserInputEnabled = false
```

适合：

- 只允许点击按钮切换页面
- 某些流程页不允许用户手势跳过
- 解决某些嵌套滑动冲突

旧 `ViewPager` 要禁用滑动，常常需要自定义 ViewPager 重写触摸事件。

### 6.5 页面动画和页面间距

`ViewPager2` 支持：

```kotlin
viewPager2.setPageTransformer { page, position ->
    page.alpha = 1 - kotlin.math.abs(position)
}
```

页面间距常常通过 `MarginPageTransformer`：

```kotlin
viewPager2.setPageTransformer(
    MarginPageTransformer(16.dp)
)
```

如果要实现一屏多页、卡片露出效果，还可以结合：

```text
clipToPadding = false
clipChildren = false
RecyclerView ItemDecoration
```

### 6.6 预加载机制不同

旧 `ViewPager` 有自己的离屏缓存逻辑。

`ViewPager2` 底层是 `RecyclerView`，所以当：

```text
offscreenPageLimit = OFFSCREEN_PAGE_LIMIT_DEFAULT
```

时，会更多依赖 `RecyclerView` 的缓存机制。

也就是说，`ViewPager2` 的页面管理更接近：

```text
RecyclerView item 的创建、绑定、回收
```

这也是为什么它的 Adapter 是 `FragmentStateAdapter`，并且有 itemId、containsItem 这类更像 RecyclerView 的概念。

### 6.7 数据更新方式不同

旧 `ViewPager` 更新页面经常会遇到：

```text
notifyDataSetChanged 不生效
getItemPosition 返回 POSITION_NONE
Fragment 不刷新
```

`ViewPager2` 因为基于 `RecyclerView.Adapter`，整体更新模型更接近 RecyclerView。

如果页面集合会动态增删，建议关注：

```kotlin
override fun getItemId(position: Int): Long
override fun containsItem(itemId: Long): Boolean
```

否则动态页面变化时，可能出现 Fragment 复用和状态对应错误。

### 6.8 嵌套滑动问题

`ViewPager2` 基于 RecyclerView，这是优点，也是坑点。

如果里面再嵌套横向 RecyclerView 或子 ViewPager2，可能出现父子抢事件。

常见处理：

- 判断滑动方向
- 内层请求父层不要拦截
- 使用官方 sample 里的 `NestedScrollableHost` 思路
- 必要时禁用外层用户滑动

### 6.9 对比表

| 对比点 | ViewPager | ViewPager2 |
|---|---|---|
| 底层实现 | 自定义 ViewGroup | RecyclerView |
| Adapter | PagerAdapter / FragmentPagerAdapter / FragmentStatePagerAdapter | RecyclerView.Adapter / FragmentStateAdapter |
| 竖向滑动 | 不原生支持 | 原生支持 |
| 禁止滑动 | 通常要自定义 | `isUserInputEnabled = false` |
| RTL | 支持较弱 | 支持更好 |
| 页面动画 | PageTransformer | PageTransformer，更灵活 |
| 动态更新 | 较麻烦 | 更接近 RecyclerView 模型 |
| 新项目推荐 | 不推荐优先选 | 推荐 |

### 6.10 面试回答版

```text
ViewPager2 和 ViewPager 最大区别是底层实现不同。

ViewPager2 基于 RecyclerView，所以 Adapter 体系变成 RecyclerView.Adapter 和 FragmentStateAdapter，也支持竖向滑动、禁用用户滑动、RTL、更好的动态更新能力。

如果旧项目中 ViewPager 使用 FragmentPagerAdapter 或 FragmentStatePagerAdapter，新项目迁移到 ViewPager2 时，一般使用 FragmentStateAdapter。

不过因为 ViewPager2 底层是 RecyclerView，所以嵌套滑动、动态 itemId、Fragment 状态复用这些问题也要特别注意。
```

---

## 7. Fragment 嵌套问题

PDF 里这一节标题有，但内容很少。这里补一版面试能讲清楚的。

### 7.1 什么是 Fragment 嵌套？

一个 Fragment 里面再放 Fragment。

比如：

```text
MainActivity
  HomeFragment
    ViewPager2
      RecommendFragment
      FollowFragment
      HotFragment
```

或者：

```text
DetailFragment
  CommentListFragment
  RelatedListFragment
```

### 7.2 嵌套 Fragment 要用 childFragmentManager

如果在 Activity 里管理 Fragment：

```kotlin
supportFragmentManager
```

如果在 Fragment 里管理子 Fragment：

```kotlin
childFragmentManager
```

不要在 Fragment 里面用 Activity 的 `supportFragmentManager` 去添加子 Fragment。

错误倾向：

```kotlin
requireActivity().supportFragmentManager
```

这样子 Fragment 会被挂到 Activity 的 FragmentManager 上，而不是当前 Fragment 的子管理器上。

可能导致：

- 生命周期层级混乱
- 父 Fragment 销毁了，子 Fragment 管理不清晰
- 返回栈行为异常
- findFragmentById/findFragmentByTag 混乱

正确理解：

```text
父 Fragment 管自己的子 Fragment，用 childFragmentManager。
```

### 7.3 嵌套 Fragment 的生命周期关系

子 Fragment 生命周期不能超过父 Fragment。

如果父 Fragment 的 View 销毁了，那么它内部承载子 Fragment 的容器也没了。

所以嵌套 Fragment 特别要注意：

```text
父 Fragment 的 onDestroyView
子 Fragment 的 View 生命周期
ViewPager2 Adapter 持有的 FragmentManager
```

ViewPager2 在 Fragment 中使用时，Adapter 构造建议传当前 Fragment：

```kotlin
class HomePagerAdapter(fragment: Fragment) : FragmentStateAdapter(fragment) {
}
```

这样它会使用当前 Fragment 的生命周期和子 FragmentManager，更符合嵌套关系。

### 7.4 嵌套 Fragment 常见问题

**问题 1：页面重建后 Fragment 重叠**

原因常见于：

```text
onCreate / onViewCreated 中无条件 add Fragment
```

Activity 或 Fragment 重建时，FragmentManager 可能已经恢复了旧 Fragment，你又 add 了一次，就重叠。

处理：

```kotlin
if (savedInstanceState == null) {
    childFragmentManager.beginTransaction()
        .replace(R.id.container, ChildFragment())
        .commit()
}
```

或者通过 tag 查找是否已存在。

**问题 2：子 Fragment 找不到父 Fragment 的 ViewModel**

要分清 ViewModel 作用域：

```kotlin
by viewModels()
by activityViewModels()
by navGraphViewModels()
```

如果子 Fragment 要和父 Fragment 共享 ViewModel，可以使用父 Fragment 作为 owner：

```kotlin
private val viewModel: ParentViewModel by viewModels({ requireParentFragment() })
```

如果要和 Activity 共享：

```kotlin
private val viewModel: SharedViewModel by activityViewModels()
```

**问题 3：嵌套 ViewPager2 滑动冲突**

比如外层横向 `ViewPager2`，内层也是横向 `RecyclerView` 或 `ViewPager2`。

处理思路：

- 内层能滑时，让父层不要拦截
- 外层必要时禁用滑动
- 根据滑动方向判断谁消费事件

### 7.5 面试回答版

```text
Fragment 嵌套时，核心是 FragmentManager 的选择。

Activity 管理一级 Fragment 用 supportFragmentManager；
Fragment 管理自己的子 Fragment 要用 childFragmentManager。

这样子 Fragment 的生命周期会跟随父 Fragment，结构更清晰。

嵌套 Fragment 常见问题有重建后重复 add 导致重叠、ViewModel 作用域选错、ViewPager2 嵌套滑动冲突。解决时要结合 savedInstanceState、tag 查找、正确的 ViewModel owner 和事件分发处理。
```

---

## 8. 这一章最终面试总结

如果面试官问你 `ViewPager & Fragment`，你可以整体这样讲：

```text
ViewPager + Fragment 的核心问题是页面缓存、生命周期和状态恢复。

Fragment 有实例生命周期和 View 生命周期，尤其要注意 onDestroyView，因为 Fragment 实例可能还在，但 View 已经销毁。

Activity 和 Fragment 传初始化参数推荐 setArguments，因为 Fragment 重建时普通字段会丢，而 arguments 会被 FragmentManager 保存恢复。

Fragment 通信要看场景：初始化参数用 arguments，运行中状态共享用 ViewModel，一次性结果可以用 Fragment Result API，传统接口回调也可以但耦合稍高。

旧 ViewPager 里，FragmentPagerAdapter 适合少量固定页面，因为它保留 Fragment 实例；FragmentStatePagerAdapter 适合页面多或动态页面，因为它可以销毁 Fragment 并保存状态。

懒加载是为了解决 ViewPager 预加载相邻页面导致的提前请求问题。旧方案用 setUserVisibleHint，但它有生命周期问题；AndroidX 后可以用 BEHAVIOR_RESUME_ONLY_CURRENT_FRAGMENT，现代项目更推荐结合 ViewModel 和 repeatOnLifecycle。

新项目优先使用 ViewPager2 + FragmentStateAdapter。ViewPager2 基于 RecyclerView，支持竖向滑动、禁用用户滑动、RTL 和更好的动态更新，但也要注意嵌套滑动和 Fragment 状态复用。
```

---

## 9. 项目里可以怎么说

### 场景一：首页 Tab

```text
我们首页是几个固定 Tab，每个 Tab 对应一个 Fragment。
旧项目里可以用 ViewPager + FragmentPagerAdapter，因为页面数量少且希望保留状态；
新项目我会优先用 ViewPager2 + FragmentStateAdapter。

页面之间共享登录状态、筛选条件这类数据时，不直接互相调用 Fragment，而是通过 Activity 作用域的共享 ViewModel。
```

### 场景二：分类页很多

```text
如果分类页很多，比如几十个频道，不适合一次性创建所有 Fragment。
旧 ViewPager 下会考虑 FragmentStatePagerAdapter；
ViewPager2 下使用 FragmentStateAdapter，并注意 itemId 和 containsItem，避免动态频道变化时状态错乱。
```

### 场景三：页面懒加载

```text
ViewPager 会预加载相邻页面，所以我不会在每个 Fragment 创建时立刻请求重接口。
我会让 ViewModel 做 loadIfNeeded，页面进入 RESUMED 或 STARTED 收集状态时再加载，并保证重复进入不会重复请求。
```

### 场景四：内存泄漏

```text
Fragment 中我会区分 Fragment 生命周期和 View 生命周期。
比如 ViewBinding 用 nullable backing field，在 onDestroyView 里置空；
Flow 收集绑定 viewLifecycleOwner，避免 View 销毁后还继续渲染 UI。
```

---

## 10. 你需要重点记住的 10 句话

1. `Fragment` 有实例生命周期，也有 View 生命周期。
2. `onDestroyView()` 后，`Fragment` 实例可能还在，但 View 已经没了。
3. `ViewBinding` 要在 `onDestroyView()` 里置空。
4. 初始化参数用 `setArguments`，不要用带参构造函数传给 Fragment。
5. 普通字段在 Fragment 重建后可能丢失，`arguments` 会被保存恢复。
6. Fragment 之间不要直接互相持有引用，优先共享 ViewModel 或 Fragment Result API。
7. `FragmentPagerAdapter` 适合少量固定页，`FragmentStatePagerAdapter` 适合大量动态页。
8. `ViewPager` 会预加载相邻页，所以懒加载要判断“真正可见”。
9. `ViewPager2` 基于 `RecyclerView`，新项目优先使用 `ViewPager2 + FragmentStateAdapter`。
10. 嵌套 Fragment 时，父 Fragment 管子 Fragment 要用 `childFragmentManager`。

---

## 11. 官方资料补充

- [FragmentStatePagerAdapter API reference](https://developer.android.com/reference/androidx/fragment/app/FragmentStatePagerAdapter)：官方已提示迁移到 `ViewPager2` 并使用 `FragmentStateAdapter`。
- [Migrate from ViewPager to ViewPager2](https://developer.android.com/develop/ui/views/animations/vp2-migration)：官方迁移指南，说明 `ViewPager2` 的 Adapter 替换、竖向滑动等能力。
- [FragmentStateAdapter API reference](https://developer.android.com/reference/androidx/viewpager2/adapter/FragmentStateAdapter)：`ViewPager2` 中用于 Fragment 页面的 Adapter。

---

## 12. Kotlin / Java 代码对照

### 12.1 Fragment newInstance + setArguments

Kotlin：

```kotlin
class UserFragment : Fragment() {
    companion object {
        private const val KEY_USER_ID = "user_id"

        fun newInstance(userId: String): UserFragment {
            return UserFragment().apply {
                arguments = bundleOf(KEY_USER_ID to userId)
            }
        }
    }
}
```

Java：

```java
public class UserFragment extends Fragment {
    private static final String KEY_USER_ID = "user_id";

    public static UserFragment newInstance(String userId) {
        UserFragment fragment = new UserFragment();
        Bundle args = new Bundle();
        args.putString(KEY_USER_ID, userId);
        fragment.setArguments(args);
        return fragment;
    }
}
```

### 12.2 ViewBinding 在 onDestroyView 释放

Kotlin：

```kotlin
private var _binding: FragmentHomeBinding? = null
private val binding get() = _binding!!

override fun onCreateView(
    inflater: LayoutInflater,
    container: ViewGroup?,
    savedInstanceState: Bundle?
): View {
    _binding = FragmentHomeBinding.inflate(inflater, container, false)
    return binding.root
}

override fun onDestroyView() {
    super.onDestroyView()
    _binding = null
}
```

Java：

```java
private FragmentHomeBinding binding;

@Override
public View onCreateView(
        LayoutInflater inflater,
        ViewGroup container,
        Bundle savedInstanceState
) {
    binding = FragmentHomeBinding.inflate(inflater, container, false);
    return binding.getRoot();
}

@Override
public void onDestroyView() {
    super.onDestroyView();
    binding = null;
}
```

### 12.3 Fragment Result API

Kotlin：

```kotlin
parentFragmentManager.setFragmentResultListener(
    "city_result",
    viewLifecycleOwner
) { _, bundle ->
    val city = bundle.getString("city")
}

parentFragmentManager.setFragmentResult(
    "city_result",
    bundleOf("city" to "Shanghai")
)
```

Java：

```java
getParentFragmentManager().setFragmentResultListener(
        "city_result",
        getViewLifecycleOwner(),
        (requestKey, bundle) -> {
            String city = bundle.getString("city");
        }
);

Bundle result = new Bundle();
result.putString("city", "Shanghai");
getParentFragmentManager().setFragmentResult("city_result", result);
```

### 12.4 ViewPager2 + FragmentStateAdapter

Kotlin：

```kotlin
class HomePagerAdapter(fragment: Fragment) : FragmentStateAdapter(fragment) {
    override fun getItemCount(): Int = 3

    override fun createFragment(position: Int): Fragment {
        return when (position) {
            0 -> RecommendFragment()
            1 -> FollowFragment()
            else -> MineFragment()
        }
    }
}
```

Java：

```java
public class HomePagerAdapter extends FragmentStateAdapter {
    public HomePagerAdapter(@NonNull Fragment fragment) {
        super(fragment);
    }

    @Override
    public int getItemCount() {
        return 3;
    }

    @NonNull
    @Override
    public Fragment createFragment(int position) {
        if (position == 0) {
            return new RecommendFragment();
        } else if (position == 1) {
            return new FollowFragment();
        } else {
            return new MineFragment();
        }
    }
}
```

### 12.5 childFragmentManager 添加子 Fragment

Kotlin：

```kotlin
if (savedInstanceState == null) {
    childFragmentManager.beginTransaction()
        .replace(R.id.container, ChildFragment())
        .commit()
}
```

Java：

```java
if (savedInstanceState == null) {
    getChildFragmentManager()
            .beginTransaction()
            .replace(R.id.container, new ChildFragment())
            .commit();
}
```
