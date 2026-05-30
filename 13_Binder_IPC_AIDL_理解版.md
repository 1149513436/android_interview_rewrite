# 13 Binder、IPC、AIDL 理解版

> 对应 PDF：第 63 页开始，`Binder 机制（IPC、AIDL 的使用）` 章节。
>
> 这一章很容易被资料讲复杂。先抓主线：Android 应用和系统服务经常运行在不同进程，进程之间内存隔离，所以需要 IPC。Binder 是 Android 最核心的 IPC 机制，AIDL 是帮我们生成 Binder 通信代码的工具。

## 0. 先建立整体画面

Android 里很多调用看起来像普通方法：

```kotlin
activityManager.getRunningAppProcesses()
contentResolver.query(...)
service.doSomething()
```

但背后可能跨了进程。

跨进程时不能直接传对象引用，因为：

```text
进程 A 的内存地址，在进程 B 中没有意义。
```

所以要把调用转换成：

```text
方法编号 + 参数序列化 + Binder 驱动传输 + 目标进程反序列化 + 执行 + 返回结果
```

这就是 Binder/AIDL 要解决的问题。

## 1. 什么是 AIDL 以及如何使用

AIDL = Android Interface Definition Language。

它的作用：

```text
定义跨进程接口，让 Android 编译器帮我们生成 Binder 通信模板代码。
```

使用步骤：

1. 创建 `.aidl` 文件，定义接口。
2. 编译后生成对应 Java 接口和 Stub/Proxy。
3. Service 中实现 `Stub`。
4. 客户端 `bindService` 后拿到 `IBinder`。
5. 通过 `asInterface` 转成接口调用。

示例：

```aidl
interface IBookManager {
    List<Book> getBooks();
    void addBook(in Book book);
}
```

服务端：

```kotlin
private val binder = object : IBookManager.Stub() {
    override fun getBooks(): MutableList<Book> = books
    override fun addBook(book: Book) {
        books.add(book)
    }
}

override fun onBind(intent: Intent): IBinder = binder
```

客户端：

```kotlin
val manager = IBookManager.Stub.asInterface(service)
manager.addBook(book)
```

看起来像普通方法调用，但实际是 Binder IPC。

## 2. AIDL 能处理哪些数据类型

常见支持：

- 基本类型：`int`、`long`、`boolean` 等。
- `String`、`CharSequence`。
- `List`、`Map`，元素也必须可序列化。
- 实现 `Parcelable` 的对象。
- 其他 AIDL 接口。

自定义对象要实现 `Parcelable`，并创建同名 `.aidl` 声明：

```aidl
parcelable Book;
```

参数方向：

| 方向 | 含义 |
|---|---|
| `in` | 客户端传给服务端 |
| `out` | 服务端写回客户端 |
| `inout` | 双向 |

实际项目多数用 `in`。

## 3. Android IPC 通信方式有哪些

常见 IPC：

| 方式 | 特点 | 场景 |
|---|---|---|
| Bundle | 简单，四大组件传参 | Activity/Service 参数 |
| Messenger | 基于 Handler，串行消息 | 简单跨进程消息 |
| AIDL | 支持复杂接口和并发调用 | 多方法、多客户端服务 |
| ContentProvider | 数据共享，天然跨进程 | 通讯录、媒体库、数据库共享 |
| Socket | 跨设备或复杂长连接 | 网络通信、进程间长连接 |
| 文件共享 | 简单但同步困难 | 低频数据共享 |

面试回答重点：

```text
简单数据用 Bundle；
结构化数据暴露用 ContentProvider；
简单消息用 Messenger；
复杂跨进程接口用 AIDL；
跨端通信或长连接用 Socket。
```

## 4. 为什么使用 Parcelable

跨进程传对象时，需要把对象打平成可传输数据。

`Serializable`：

- Java 标准序列化。
- 使用简单。
- 反射较多，性能相对差。
- 会产生较多临时对象。

`Parcelable`：

- Android 专门设计。
- 手动写入 Parcel。
- 性能更好，适合内存间传输。
- 代码稍多。

面试表达：

```text
Android IPC 更推荐 Parcelable，因为它是为 Android 内存序列化设计的，效率通常比 Serializable 更高。Serializable 更适合持久化或简单场景。
```

## 5. Android 图像显示相关流程、Vsync 信号

虽然这一题放在 Binder 章节里，但它更接近 View/渲染。

简单链路：

```text
App UI 线程处理输入/动画/布局/绘制
RenderThread 或硬件渲染生成绘制命令
Surface 提交 Buffer
SurfaceFlinger 合成多个窗口
屏幕按 Vsync 刷新显示
```

`Vsync` 是垂直同步信号，告诉系统下一帧的节奏。

Android 用 `Choreographer` 接收 Vsync，调度：

- input
- animation
- traversal（measure/layout/draw）

如果一帧超过 16.6ms（60Hz），就可能掉帧。

## 6. Android 中进程和线程的关系

进程：

```text
资源分配单位，有独立内存空间。
```

线程：

```text
CPU 调度单位，同一进程内线程共享内存。
```

Android App 默认运行在自己的 Linux 进程中。一个进程里至少有主线程，也可以创建多个子线程。

区别：

- 进程间内存隔离，通信要 IPC。
- 线程间共享内存，通信可用 Handler、锁、队列等。
- 进程切换成本高于线程。

## 7. 为何需要 IPC，多进程会出现什么问题

需要 IPC 的场景：

- App 与系统服务通信。
- 一个 App 拆多进程。
- 不同 App 共享数据。
- 独立进程隔离高风险模块，如 WebView、播放器、推送。

多进程问题：

- 静态变量和单例不共享。
- Application 会在每个进程初始化。
- SharedPreferences 多进程一致性问题。
- 线程同步手段失效，因为内存不共享。
- 调试和崩溃定位更复杂。
- 数据传输有大小限制和序列化成本。

## 8. 为什么 Android 新增 Binder 作为主要 IPC

相比传统 IPC：

- Socket 通用但开销较大，接口语义不直接。
- 管道/消息队列功能有限。
- 共享内存同步复杂。

Binder 优点：

- 性能较好，拷贝次数相对少。
- 支持 C/S 调用模型，像调用方法一样。
- 支持身份校验，能拿到调用方 UID/PID。
- 系统服务统一基于 Binder 管理。
- 支持对象引用语义，便于系统架构设计。

一句话：

```text
Binder 是 Android 为系统服务和应用通信设计的高性能、安全、面向对象的 IPC 机制。
```

## 9. 什么是 Binder

Binder 可以从三个角度理解：

1. 一种 IPC 机制。
2. 一个 Linux 内核驱动。
3. Android 中的一个类/对象模型。

常见角色：

| 角色 | 作用 |
|---|---|
| Client | 调用服务的一方 |
| Server | 提供服务的一方 |
| ServiceManager | 管理服务注册和查找 |
| Binder Driver | 内核驱动，负责跨进程传输 |

## 10. Binder 原理

简化流程：

```text
Server 向 ServiceManager 注册服务
Client 向 ServiceManager 查询服务
Client 拿到 Binder 代理
Client 调用代理方法
代理把参数写入 Parcel
Binder 驱动把数据传给 Server
Server Stub 反序列化并执行方法
Server 把结果写回 Parcel
Client 读取结果
```

在 AIDL 中：

- `Stub`：服务端骨架。
- `Proxy`：客户端代理。
- `transact`：客户端发起 Binder 调用。
- `onTransact`：服务端接收并分发调用。

## 11. 使用 Binder 传输数据的具体过程

以 AIDL 方法调用为例：

```text
Client 调用 Proxy.addBook(book)
Proxy 创建 Parcel
Proxy 写入接口 token 和参数
Proxy 调用 remote.transact(code, data, reply, flags)
Binder 驱动切到服务端
Stub.onTransact 根据 code 判断方法
Stub 从 Parcel 读取参数
执行 addBook
把结果或异常写入 reply
Proxy 读取 reply
```

重点不是背每个方法，而是理解：

```text
跨进程方法调用 = 代理对象 + Parcel 序列化 + Binder 驱动 + Stub 分发。
```

## 12. ServiceManager 的作用

ServiceManager 类似 Binder 世界的“服务注册中心”。

系统服务启动后会注册：

```text
name -> Binder
```

客户端通过名字查找：

```text
getService("activity")
```

拿到 Binder 代理后才能调用系统服务。

面试表达：

```text
ServiceManager 负责系统服务的注册和查询。服务端把 Binder 注册进去，客户端按名称获取 Binder 代理，从而发起跨进程调用。
```

## 13. AIDL 关键类、方法和工作流程

关键结构：

- `IInterface`：AIDL 接口基类。
- `Stub`：服务端抽象类，继承 Binder。
- `Proxy`：客户端代理。
- `asInterface`：把 IBinder 转成接口。
- `transact`：客户端发请求。
- `onTransact`：服务端分发请求。

`asInterface` 会判断：

```text
如果同进程，直接返回本地接口；
如果跨进程，返回 Proxy。
```

这就是 Binder 的一个优化点。

## 14. 如何优化多模块都使用 AIDL 的情况

问题：

```text
多个模块都依赖同一份 AIDL，容易重复、版本不一致。
```

优化：

- 抽出独立 `aidl-api` 模块。
- 统一管理 AIDL 文件和 Parcelable。
- 接口版本化，避免强制升级导致兼容问题。
- 业务接口少暴露，参数尽量稳定。
- 对外只暴露服务门面，内部模块不要直接互相跨进程乱调。

## 15. Binder 传输大小限制

Binder 单次事务缓冲区有限，通常面试会说约 1MB 级别限制。

传输过大可能导致：

```text
TransactionTooLargeException
```

常见场景：

- Intent/Bundle 传大 Bitmap。
- Activity 之间传大 List。
- AIDL 一次传大量数据。

解决：

- 传 id，不传大对象。
- 大数据放文件/数据库/ContentProvider。
- 分页传输。
- 共享内存或文件描述符。

## 16. Binder 驱动加载重要步骤

初中级面试不太会深挖驱动源码。可以知道：

```text
Binder 驱动运行在内核层，负责进程间数据传递、线程唤醒、Binder 对象引用管理。
```

如果被追问，回答方向：

- 驱动初始化。
- 创建设备节点。
- 进程打开 binder 设备。
- mmap 映射内核缓冲区。
- ioctl 进行读写和命令交互。

## 17. 系统服务和 bindService 启动服务的区别

系统服务：

- 通常由 SystemServer 启动。
- 注册到 ServiceManager。
- 例如 AMS、WMS、PMS。
- 面向整个系统。

`bindService` 的服务：

- App 组件 Service。
- 通过 AMS 管理绑定。
- 面向应用或跨应用业务。
- 客户端通过 `ServiceConnection` 拿到 IBinder。

## 18. Activity 的 bindService 流程

简化理解：

```text
Activity.bindService
  -> ContextImpl
  -> AMS
  -> 找到或启动目标 Service
  -> Service.onCreate
  -> Service.onBind 返回 IBinder
  -> AMS 回调客户端 ServiceConnection.onServiceConnected
```

跨进程时，拿到的是 Binder 代理。

## 19. 不通过 AIDL 手写 Binder 通信

AIDL 只是帮我们生成 Stub/Proxy。

不用 AIDL 也可以：

- 服务端继承 `Binder`。
- 自己定义方法。
- 同进程直接强转调用。
- 跨进程时需要自己处理 `transact/onTransact/Parcel`，比较麻烦。

面试表达：

```text
AIDL 不是 Binder 的唯一方式，它只是自动生成 Binder 模板代码。手写 Binder 也能实现跨进程通信，但需要自己处理 code 分发、Parcel 读写和接口转换。
```

## 20. Binder 面试最终总结

```text
Android 多进程内存隔离，所以需要 IPC。

Binder 是 Android 最核心的 IPC 机制，可以理解成客户端通过 Proxy 调用服务端 Stub，中间通过 Parcel 序列化数据，并由 Binder 驱动完成跨进程传输。

AIDL 是接口描述语言，编译后生成 Stub 和 Proxy，简化 Binder 通信。

ServiceManager 负责系统服务注册和查询，类似 Binder 服务注册中心。

使用 Binder 要注意 Parcelable 序列化、线程安全、接口版本、传输大小限制，不能通过 Intent 或 AIDL 传大对象。
```

## 21. Kotlin / Java 代码对照

### 21.1 AIDL 文件

Kotlin 和 Java 使用同一份 AIDL：

```aidl
interface IBookManager {
    List<Book> getBooks();
    void addBook(in Book book);
}
```

### 21.2 Service 端实现

Kotlin：

```kotlin
class BookService : Service() {
    private val books = mutableListOf<Book>()

    private val binder = object : IBookManager.Stub() {
        override fun getBooks(): MutableList<Book> = books

        override fun addBook(book: Book) {
            books.add(book)
        }
    }

    override fun onBind(intent: Intent): IBinder = binder
}
```

Java：

```java
public class BookService extends Service {
    private final List<Book> books = new ArrayList<>();

    private final IBookManager.Stub binder = new IBookManager.Stub() {
        @Override
        public List<Book> getBooks() {
            return books;
        }

        @Override
        public void addBook(Book book) {
            books.add(book);
        }
    };

    @Override
    public IBinder onBind(Intent intent) {
        return binder;
    }
}
```

### 21.3 客户端绑定 Service

Kotlin：

```kotlin
private val connection = object : ServiceConnection {
    override fun onServiceConnected(name: ComponentName, service: IBinder) {
        val manager = IBookManager.Stub.asInterface(service)
        manager.addBook(Book("Android"))
    }

    override fun onServiceDisconnected(name: ComponentName) {
    }
}
```

Java：

```java
private final ServiceConnection connection = new ServiceConnection() {
    @Override
    public void onServiceConnected(ComponentName name, IBinder service) {
        IBookManager manager = IBookManager.Stub.asInterface(service);
        try {
            manager.addBook(new Book("Android"));
        } catch (RemoteException e) {
            e.printStackTrace();
        }
    }

    @Override
    public void onServiceDisconnected(ComponentName name) {
    }
};
```
