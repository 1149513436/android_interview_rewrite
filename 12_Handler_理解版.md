# 12 Handler 理解版

> 对应 PDF：第 54 页开始，`Handler` 章节。
>
> Handler 问题很多，但主线只有一条：Android 如何用消息队列把任务切换到指定线程执行，尤其是切回主线程更新 UI。

## 0. Handler 机制总览

核心角色：

```text
Handler：发送和处理消息
Message：消息本身
MessageQueue：消息队列
Looper：循环取消息
ThreadLocal：让每个线程保存自己的 Looper
```

整体流程：

```text
Handler.sendMessage/post
  -> MessageQueue.enqueueMessage
  -> Looper.loop 不断取消息
  -> msg.target.dispatchMessage
  -> Handler.handleMessage / callback / Runnable
```

一句话：

```text
Handler 把任务放进某个线程的 MessageQueue，Looper 在这个线程里取出任务并执行。
```

## 1. Handler 的作用、要素和流程

作用：

- 线程切换，例如子线程切主线程更新 UI。
- 延迟任务，例如 `postDelayed`。
- 消息串行化，同一线程按队列处理任务。
- Framework 内部调度，例如 ActivityThread 主线程消息。

要素：

| 角色 | 作用 |
|---|---|
| Message | 携带 what、obj、callback、target |
| MessageQueue | 按执行时间排序的消息队列 |
| Looper | 不断从队列取消息 |
| Handler | 发送消息，并最终处理消息 |

## 2. 一个线程能有几个 Handler、几个 Looper、几个 MessageQueue

一个线程：

```text
可以有多个 Handler
只能有一个 Looper
只能有一个 MessageQueue
```

原因：

- `Looper.prepare()` 会通过 `ThreadLocal` 给当前线程保存 Looper。
- 同一线程再次 `prepare()` 会抛异常。
- `MessageQueue` 是 Looper 创建时一起创建的。
- 多个 Handler 可以绑定同一个 Looper。

所以：

```text
Handler 多对一 Looper；
Looper 一对一 MessageQueue；
Looper 通过 ThreadLocal 和线程绑定。
```

## 3. 子线程可以直接 new Handler 吗

不可以直接：

```kotlin
Handler()
```

如果当前子线程没有调用 `Looper.prepare()`，会报错。

正确方式：

```kotlin
Thread {
    Looper.prepare()
    val handler = Handler(Looper.myLooper()!!)
    Looper.loop()
}.start()
```

但实际项目更推荐：

```kotlin
val handlerThread = HandlerThread("worker")
handlerThread.start()
val handler = Handler(handlerThread.looper)
```

## 4. 为什么主线程可以直接创建 Handler

因为主线程启动时，系统已经帮它准备好了 Looper。

大致在 `ActivityThread.main()` 中：

```text
Looper.prepareMainLooper()
ActivityThread attach
Looper.loop()
```

所以主线程天然有主 Looper：

```kotlin
Handler(Looper.getMainLooper())
```

## 5. Handler 引起内存泄漏的原因和解决

典型问题：

```kotlin
class MainActivity : Activity() {
    private val handler = Handler()
}
```

如果 Handler 是匿名内部类或非静态内部类，它会隐式持有外部 Activity。

当发送延迟消息：

```kotlin
handler.postDelayed({ updateUi() }, 10_000)
```

消息队列中 Message 持有 Runnable，Runnable/Handler 又持有 Activity。Activity 即使 finish，也可能被延迟消息引用，无法回收。

引用链：

```text
MessageQueue -> Message -> Handler/Runnable -> Activity
```

解决：

1. 使用静态内部类 + 弱引用。
2. Kotlin 中避免长时间延迟匿名任务持有 Activity。
3. `onDestroy` 中移除消息：

```kotlin
handler.removeCallbacksAndMessages(null)
```

4. 更现代：使用 `lifecycleScope`、协程、ViewModel。

面试表达：

```text
Handler 泄漏通常是因为延迟消息还在队列中，Message 间接持有 Handler，而 Handler 又持有 Activity。解决方式是静态 Handler + WeakReference，或者在 onDestroy 移除消息。
```

## 6. 为什么系统不建议子线程访问 UI

核心原因：

```text
Android View 体系不是线程安全的。
```

如果多个线程同时修改 View：

- 需要大量锁，影响性能。
- 容易产生状态不一致。
- 绘制、布局、事件分发都在主线程模型下设计。

所以 Android 规定：

```text
UI 操作应该在主线程执行。
```

子线程更新 UI 要切回主线程：

```kotlin
Handler(Looper.getMainLooper()).post {
    textView.text = "done"
}
```

## 7. Looper 死循环为什么不会导致应用卡死

`Looper.loop()` 确实是死循环，但它不是一直空转消耗 CPU。

当没有消息时，`MessageQueue.next()` 会阻塞等待。

可以理解为：

```text
有消息就处理；
没消息就睡眠；
新消息来了再唤醒。
```

真正导致卡死的是：

```text
某个消息执行太久，主线程无法处理后续输入、绘制、生命周期消息。
```

所以主线程 Looper 死循环不是 ANR 原因，耗时任务在主线程执行才是。

## 8. postDelayed 后消息队列有什么变化

`postDelayed` 本质是发送一个带执行时间的 Message。

```kotlin
handler.postDelayed(runnable, 10_000)
```

等价于：

```text
Message.when = 当前时间 + 10s
插入 MessageQueue
```

`MessageQueue` 不是普通 FIFO，而是按 `when` 排序的单链表。

如果先发 10s，再发 1s：

```text
1s 的消息会排到 10s 消息前面
```

Looper 每次取队头，如果还没到执行时间，就阻塞到对应时间或新消息到来。

## 9. Message 如何创建，哪种更好

常见方式：

```kotlin
Message()
Message.obtain()
handler.obtainMessage()
```

推荐：

```kotlin
Message.obtain()
handler.obtainMessage()
```

原因：

```text
Message 内部有对象池，obtain 可以复用 Message，减少频繁创建对象和 GC。
```

## 10. post 和 sendMessage 的区别

`post(Runnable)`：

```text
把 Runnable 包装进 Message.callback
```

`sendMessage(Message)`：

```text
发送自定义 Message，通过 what/obj 等字段区分业务
```

最终都会进入 MessageQueue。

分发逻辑：

```text
如果 msg.callback 不为空，执行 Runnable；
否则如果 Handler.callback 处理了，结束；
否则调用 Handler.handleMessage。
```

适用：

- 简单切线程：`post`
- 需要消息类型和参数：`sendMessage`

## 11. MessageQueue 是什么数据结构

MessageQueue 名字叫队列，但底层更接近：

```text
按执行时间 when 排序的单链表
```

它要支持：

- 即时消息。
- 延迟消息。
- 按时间取下一条要执行的消息。
- 同步屏障和异步消息。

所以不是普通 FIFO。

## 12. ThreadLocal 在 Handler 中的作用

`ThreadLocal` 用来保存“当前线程自己的 Looper”。

```text
Thread A -> Looper A
Thread B -> Looper B
```

通过：

```kotlin
Looper.myLooper()
```

拿到的是当前线程的 Looper。

这就保证：

```text
每个线程只能有自己的 Looper，不会互相拿错。
```

## 13. HandlerThread 是什么

`HandlerThread` 是一个带 Looper 的线程。

普通 Thread 没有 Looper，不能直接创建 Handler。

HandlerThread 内部帮你做了：

```text
启动线程
Looper.prepare()
Looper.loop()
```

使用：

```kotlin
val thread = HandlerThread("download")
thread.start()
val handler = Handler(thread.looper)
```

适合：

- 串行后台任务。
- 不想每次都创建线程。
- 需要 Handler 消息调度的后台线程。

注意：

```kotlin
thread.quitSafely()
```

及时退出。

## 14. IdleHandler 是什么

`IdleHandler` 是 MessageQueue 空闲时执行的回调。

```kotlin
Looper.myQueue().addIdleHandler {
    // 队列空闲时执行
    false // 返回 false 表示只执行一次
}
```

适合：

- 启动后延迟初始化非关键任务。
- 主线程空闲时做轻量工作。

不适合：

- 耗时任务。
- 必须立即执行的任务。

面试表达：

```text
IdleHandler 可以在主线程消息队列空闲时执行低优先级任务，比如启动后的延迟初始化，但任务不能重，否则仍然会造成卡顿。
```

## 15. 同步屏障和异步消息

同步屏障可以理解为：

```text
暂时挡住普通同步消息，让异步消息优先执行。
```

典型场景是 UI 刷新。

`Choreographer` 接收到 Vsync 后，需要优先执行输入、动画、绘制相关任务。如果队列前面有很多普通同步消息，可能影响下一帧。

同步屏障插入后：

```text
同步消息被挡住
异步消息可以越过屏障执行
```

这就是为什么有些系统 UI 消息会标记为异步。

## 16. quit 和 quitSafely 区别

`quit()`：

```text
直接退出，队列里未处理消息不再处理。
```

`quitSafely()`：

```text
已经到期的消息会处理完，未到期的延迟消息不再处理，然后退出。哈哈哈哈哈哈
```

后台 HandlerThread 退出时更推荐：

```kotlin
handlerThread.quitSafely()
```

## 17. Handler 如何实现线程切换

关键点：

```text
Handler 绑定哪个 Looper，handleMessage 就在哪个 Looper 所在线程执行。
```

例如子线程切主线程：

```kotlin
val mainHandler = Handler(Looper.getMainLooper())

Thread {
    val result = loadData()
    mainHandler.post {
        render(result)
    }
}.start()
```

`post` 是在子线程调用的，但 Runnable 最终进入主线程 MessageQueue，由主线程 Looper 执行。

## 18. Handler 如何区分多个 Handler

Message 里有一个字段：

```text
target
```

当调用：

```kotlin
handler.sendMessage(msg)
```

内部会设置：

```text
msg.target = handler
```

Looper 取出消息后：

```text
msg.target.dispatchMessage(msg)
```

所以即使一个线程有多个 Handler，也能知道消息该交给哪个 Handler。

## 19. MessageQueue.enqueueMessage 如何线程同步

多个线程都可能往同一个 MessageQueue 发消息。

比如很多子线程都向主线程 Handler 发消息。

所以入队需要加锁，保证链表结构安全。

同时如果新消息插入到队头，或者队列正在阻塞等待，需要唤醒 Looper。

## 20. 子线程能不能用 MainLooper 创建 Handler

可以。

```kotlin
Thread {
    val handler = Handler(Looper.getMainLooper())
    handler.post {
        // 运行在主线程
    }
}.start()
```

注意：

```text
Handler 创建在哪个线程不重要；
Handler 绑定的 Looper 决定消息在哪个线程执行。
```

## 21. 软引用和弱引用区别

弱引用：

```text
只要发生 GC，如果对象只被弱引用引用，就会被回收。
```

软引用：

```text
内存不足时才更倾向被回收。
```

早期图片缓存有人用软引用，但现在更推荐明确大小的 `LruCache`，因为软引用回收时机不可控。

## 22. Handler 面试最终总结

```text
Handler 机制由 Handler、Message、MessageQueue、Looper 组成。

Handler 负责发送消息，MessageQueue 按执行时间保存消息，Looper 在所属线程中不断取消息，最后交给 Message.target，也就是对应 Handler 处理。

一个线程只能有一个 Looper 和一个 MessageQueue，但可以有多个 Handler。Looper 通过 ThreadLocal 和线程绑定。

Handler 能实现线程切换，是因为 Handler 绑定了目标线程的 Looper。在哪个线程发送消息不重要，消息最终在哪个线程执行取决于 Looper。

Handler 泄漏通常是因为延迟消息间接持有 Activity，解决方式是在销毁时移除消息，或使用静态内部类加弱引用。
```

## 23. Kotlin / Java 代码对照

### 23.1 主线程 Handler

Kotlin：

```kotlin
val mainHandler = Handler(Looper.getMainLooper())
mainHandler.post {
    textView.text = "done"
}
```

Java：

```java
Handler mainHandler = new Handler(Looper.getMainLooper());
mainHandler.post(new Runnable() {
    @Override
    public void run() {
        textView.setText("done");
    }
});
```

### 23.2 子线程创建 Looper + Handler

Kotlin：

```kotlin
Thread {
    Looper.prepare()
    val handler = Handler(Looper.myLooper()!!)
    Looper.loop()
}.start()
```

Java：

```java
new Thread(new Runnable() {
    @Override
    public void run() {
        Looper.prepare();
        Handler handler = new Handler(Looper.myLooper());
        Looper.loop();
    }
}).start();
```

### 23.3 HandlerThread

Kotlin：

```kotlin
val handlerThread = HandlerThread("worker")
handlerThread.start()
val workerHandler = Handler(handlerThread.looper)
workerHandler.post {
    doWork()
}
```

Java：

```java
HandlerThread handlerThread = new HandlerThread("worker");
handlerThread.start();
Handler workerHandler = new Handler(handlerThread.getLooper());
workerHandler.post(new Runnable() {
    @Override
    public void run() {
        doWork();
    }
});
```

### 23.4 避免 Handler 泄漏

Kotlin：

```kotlin
override fun onDestroy() {
    handler.removeCallbacksAndMessages(null)
    super.onDestroy()
}
```

Java：

```java
@Override
protected void onDestroy() {
    handler.removeCallbacksAndMessages(null);
    super.onDestroy();
}
```

Java 静态内部类写法：

```java
private static class SafeHandler extends Handler {
    private final WeakReference<MainActivity> activityRef;

    SafeHandler(MainActivity activity) {
        super(Looper.getMainLooper());
        activityRef = new WeakReference<>(activity);
    }

    @Override
    public void handleMessage(Message msg) {
        MainActivity activity = activityRef.get();
        if (activity == null) {
            return;
        }
        activity.handleMessage(msg);
    }
}
```
