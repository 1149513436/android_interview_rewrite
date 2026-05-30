# Android 八股文理解版阅读索引（截至 Java 篇前）

> 整理范围：从 PDF 第 39 页 `Viewpager&Fragment`，继续到第 166 页 `EventBus` 结束。第 167 页开始进入 `Java篇`，本轮未整理。

## 阅读顺序

1. [08_ViewPager_Fragment_理解版.md](./08_ViewPager_Fragment_理解版.md)
2. [09_WebView_理解版.md](./09_WebView_理解版.md)
3. [10_Bitmap_理解版.md](./10_Bitmap_理解版.md)
4. [11_MVC_MVP_MVVM_理解版.md](./11_MVC_MVP_MVVM_理解版.md)
5. [12_Handler_理解版.md](./12_Handler_理解版.md)
6. [13_Binder_IPC_AIDL_理解版.md](./13_Binder_IPC_AIDL_理解版.md)
7. [14_线程_理解版.md](./14_线程_理解版.md)
8. [15_性能优化_理解版.md](./15_性能优化_理解版.md)
9. [16_JNI_理解版.md](./16_JNI_理解版.md)
10. [17_屏幕适配_理解版.md](./17_屏幕适配_理解版.md)
11. [18_设计模式_理解版.md](./18_设计模式_理解版.md)
12. [19_Android进阶延伸点_理解版.md](./19_Android进阶延伸点_理解版.md)
13. [20_Android开源库分析面试_理解版.md](./20_Android开源库分析面试_理解版.md)

## 使用建议

每一章都按这个顺序读：

```text
先看“理解主线”
再看每个小节的原理解释
然后背“面试表达”
最后补自己的项目例子
```

不要一次性硬背全部内容。两年经验面试更看重：

- 能不能把机制讲成自己的话。
- 能不能说出常见坑。
- 能不能结合项目做取舍。
- 能不能从“是什么”讲到“为什么”。

## 代码示例说明

后续整理中，涉及 Android API 的关键代码会尽量提供 Kotlin / Java 两个版本：

```text
Kotlin：对应现代 Android、协程、Flow、Compose/Jetpack 项目
Java：对应传统项目、老代码维护、Framework/源码资料阅读
```

如果某个小节只有概念没有代码，文档不会硬塞示例；如果涉及常见写法，例如 Handler、Fragment、WebView、Bitmap、AIDL、线程池、OkHttp/Retrofit/Glide，会优先补双版本对照。
