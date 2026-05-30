# 10 Bitmap 理解版

> 对应 PDF：第 44 页开始的 `Bitmap` 章节，以及第 87 页出现的 Bitmap 补充题。
>
> Bitmap 面试的核心不是背公式，而是分清：图片文件大小、图片尺寸、解码后内存、资源目录密度、缓存策略，这几个不是一回事。

## 0. Bitmap 的理解主线

一张图片从磁盘到屏幕，经历的是：

```text
图片文件（jpg/png/webp）
  -> 解码
Bitmap 像素内存
  -> ImageView / Canvas 绘制
屏幕显示
```

很多人会混淆：

```text
文件大小 100KB
不代表 Bitmap 内存也是 100KB
```

Bitmap 占用内存主要看：

```text
解码后的宽 * 解码后的高 * 每个像素字节数
```

如果是资源目录里的图片，还要考虑密度缩放：

```text
targetDensity / inDensity
```

## 1. Bitmap 内存占用如何计算

### 1.1 基础公式

```text
Bitmap 内存 = 宽 * 高 * 每个像素占用字节数
```

常见 `Bitmap.Config`：

| Config | 每像素大小 | 特点 |
|---|---:|---|
| `ALPHA_8` | 1 byte | 只有透明度 |
| `RGB_565` | 2 byte | 无透明度，颜色精度较低，省内存 |
| `ARGB_4444` | 2 byte | 已废弃，颜色效果差 |
| `ARGB_8888` | 4 byte | 默认常用，质量好，内存高 |

例如一张 `1000 * 500` 的 `ARGB_8888`：

```text
1000 * 500 * 4 = 2,000,000 byte ≈ 1.9 MB
```

### 1.2 为什么 drawable 目录会影响内存

如果从 `res/drawable-*` 加载图片，Android 会根据图片所在目录密度和设备密度做缩放。

近似公式：

```text
缩放后宽 = 原始宽 * targetDensity / inDensity
缩放后高 = 原始高 * targetDensity / inDensity
内存 = 缩放后宽 * 缩放后高 * 每像素字节数
```

例如图片放在 `drawable-xhdpi`，但设备是 `xxhdpi`：

```text
inDensity = 320
targetDensity = 480
缩放比例 = 480 / 320 = 1.5
```

宽高都会变成 1.5 倍，内存会变成：

```text
1.5 * 1.5 = 2.25 倍
```

这就是为什么图片放错目录可能导致内存暴涨。

### 1.3 从 SD 卡加载为什么不同

从文件路径加载：

```kotlin
BitmapFactory.decodeFile(path)
```

通常不会自动按资源目录密度缩放，更多按图片原始像素解码。

所以面试可以说：

```text
资源目录加载会受 density 影响；文件路径加载通常按原始尺寸解码。
```

## 2. getByteCount 和 getAllocationByteCount 区别

`getByteCount()`：

```text
当前 Bitmap 按宽高和 Config 计算出来需要的字节数。
```

`getAllocationByteCount()`：

```text
Bitmap 实际分配的内存大小。
```

在普通情况下二者可能相等。

但在 Bitmap 复用场景下，例如使用 `inBitmap`，一个较大的内存块被复用来装较小图片：

```text
getByteCount：新图片理论需要的大小
getAllocationByteCount：复用内存块真实占用大小
```

所以可能出现：

```text
getAllocationByteCount > getByteCount
```

面试回答：

```text
getByteCount 看的是当前 Bitmap 内容需要多少内存，getAllocationByteCount 看的是底层实际分配了多少内存。Bitmap 复用时，实际分配内存可能比当前图片需要的更大。
```

## 3. Bitmap 的压缩方式

### 3.1 质量压缩

质量压缩通常指：

```kotlin
bitmap.compress(Bitmap.CompressFormat.JPEG, quality, outputStream)
```

它主要影响：

```text
压缩后的文件大小
```

不直接影响：

```text
这个 Bitmap 在内存中的大小
```

因为只要 Bitmap 已经解码成 `width * height * ARGB_8888`，它在内存中仍然占那么多。

所以：

```text
质量压缩适合上传、保存文件；
不适合解决 ImageView 显示大图导致的 OOM。
```

### 3.2 采样率压缩 inSampleSize

采样率压缩会减少解码后的宽高。

```kotlin
val options = BitmapFactory.Options().apply {
    inSampleSize = 2
}
val bitmap = BitmapFactory.decodeFile(path, options)
```

如果 `inSampleSize = 2`：

```text
宽变为 1/2
高变为 1/2
内存约变为 1/4
```

这是加载大图时最常见的内存优化方式。

### 3.3 Config 压缩

把 `ARGB_8888` 改成 `RGB_565`：

```kotlin
val options = BitmapFactory.Options().apply {
    inPreferredConfig = Bitmap.Config.RGB_565
}
```

内存从每像素 4 byte 变成 2 byte。

适合：

- 不需要透明度的图片。
- 对色彩精度要求没那么高的场景。

不适合：

- 有透明通道的图片。
- 渐变、精细图片，可能有色带。

### 3.4 尺寸压缩 / Matrix 缩放

`Matrix` 缩放是在已有 Bitmap 基础上生成新 Bitmap：

```kotlin
val matrix = Matrix().apply {
    setScale(0.5f, 0.5f)
}
val scaled = Bitmap.createBitmap(bitmap, 0, 0, bitmap.width, bitmap.height, matrix, true)
```

注意：

```text
如果原图已经完整解码进内存，再 Matrix 缩放，峰值内存可能更高。
```

加载超大图时，优先用 `inSampleSize` 在解码阶段缩小，而不是先解码大图再缩放。

### 3.5 面试回答版

```text
Bitmap 压缩要分清目的。

质量压缩主要减少文件体积，适合上传和保存，但不改变已经解码出来的 Bitmap 内存大小。

采样率压缩通过 inSampleSize 降低解码后的宽高，会明显减少内存。

Config 压缩通过 RGB_565 等方式减少每个像素字节数。

Matrix 缩放可以改变尺寸，但如果先完整解码大图再缩放，峰值内存可能仍然很高。
```

## 4. LruCache 原理

### 4.1 LRU 是什么

LRU = Least Recently Used，最近最少使用。

它的思想：

```text
最近用过的数据更可能再次被用到；
很久没用的数据可以优先淘汰。
```

### 4.2 LruCache 如何实现

Android 的 `LruCache` 底层核心是 `LinkedHashMap`。

`LinkedHashMap` 可以按访问顺序维护元素。

当访问一个 key：

```text
这个元素被移动到链表尾部
```

当缓存超过最大容量：

```text
从链表头部移除最久未使用的元素
```

### 4.3 图片内存缓存怎么设大小

通常不会按图片数量限制，而是按内存大小限制。

```kotlin
val cache = object : LruCache<String, Bitmap>(maxSize) {
    override fun sizeOf(key: String, value: Bitmap): Int {
        return value.byteCount
    }
}
```

因为一张大图可能比几十张小图还占内存。

## 5. DiskLruCache 原理

`DiskLruCache` 是磁盘 LRU 缓存。

它需要解决的问题：

- 缓存文件放哪里？
- key 和文件如何映射？
- 写入失败怎么办？
- App 重启后如何恢复缓存记录？
- 超过磁盘上限如何淘汰？

### 5.1 Journal 文件

`DiskLruCache` 用 journal 记录操作日志。

常见记录：

| 标记 | 含义 |
|---|---|
| `DIRTY` | 正在写入 |
| `CLEAN` | 写入成功，可读取 |
| `READ` | 读取了一次 |
| `REMOVE` | 删除缓存 |

写入流程大致：

```text
写 DIRTY
写临时文件
成功则 commit，记录 CLEAN
失败则 abort，记录 REMOVE
```

这样即使中途崩溃，下次也能根据 journal 恢复一致状态。

### 5.2 Snapshot 和 Editor

`Snapshot`：

```text
缓存项的只读快照，用来读缓存。
```

`Editor`：

```text
缓存项的编辑器，用来写缓存。
```

面试不用背源码细节，理解这句话就够：

```text
DiskLruCache 通过 journal 保证磁盘缓存操作可恢复，通过 LinkedHashMap 维护 LRU 顺序，超过大小时淘汰最久未使用的文件。
```

## 6. 如何设计一个图片加载库

可以按这条链路回答：

```text
请求封装
内存缓存
磁盘缓存
网络下载
解码压缩
显示绑定
生命周期管理
失败重试
```

一个基本图片加载库需要：

1. 内存缓存：`LruCache<String, Bitmap>`。
2. 磁盘缓存：DiskLruCache 或文件缓存。
3. 网络层：下载图片。
4. 解码层：按目标 ImageView 尺寸采样压缩。
5. 占位图和失败图。
6. 请求取消：列表滑动时 item 复用要取消旧请求。
7. 生命周期感知：Activity/Fragment 销毁后不再回调。
8. 防止错位：ImageView 复用时校验 tag 或 requestId。

面试表达：

```text
图片加载库核心是三级链路：先查内存缓存，再查磁盘缓存，最后网络下载。下载后要按目标尺寸解码，避免大图直接进内存。显示时要处理列表复用导致的错位，并绑定生命周期避免页面销毁后回调。
```

## 7. 如何加载一张非常大的图片

比如长图、地图、超大照片，不应该直接：

```kotlin
BitmapFactory.decodeFile(path)
```

否则可能 OOM。

处理步骤：

1. 先用 `inJustDecodeBounds = true` 只读取宽高。
2. 根据目标显示尺寸计算 `inSampleSize`。
3. 按采样率解码缩略图。
4. 如果需要查看局部高清，使用 `BitmapRegionDecoder` 分块加载。

示例思路：

```kotlin
val options = BitmapFactory.Options().apply {
    inJustDecodeBounds = true
}
BitmapFactory.decodeFile(path, options)

options.inSampleSize = calculateInSampleSize(options, reqWidth, reqHeight)
options.inJustDecodeBounds = false
val bitmap = BitmapFactory.decodeFile(path, options)
```

对于超大图浏览器：

```text
缩略图负责整体预览；
BitmapRegionDecoder 负责按屏幕区域加载局部高清。
```

## 8. drawable-xxhdpi 移到 drawable-xhdpi，内存如何变化

假设设备密度不变，图片从高密度目录移动到低密度目录：

```text
inDensity 变小
targetDensity / inDensity 变大
解码后宽高变大
内存变大
```

例如设备是 `xxhdpi = 480`：

- 图片放 `xxhdpi`：缩放比例 `480 / 480 = 1`
- 图片放 `xhdpi = 320`：缩放比例 `480 / 320 = 1.5`

内存变化：

```text
宽高各 1.5 倍
内存约 2.25 倍
```

所以图片资源要放在合适密度目录，或者放 `drawable-nodpi` 避免系统按密度缩放。

## 9. 多密度目录加载优先级

Android 会根据设备密度选择最合适的资源。

大致密度：

| 目录 | dpi |
|---|---:|
| ldpi | 120 |
| mdpi | 160 |
| hdpi | 240 |
| xhdpi | 320 |
| xxhdpi | 480 |
| xxxhdpi | 640 |

系统会优先找最匹配当前设备密度的资源。如果没有，会选择其他密度资源并按比例缩放。

关键理解：

```text
选哪个目录，不只是影响清晰度，也影响解码后的内存。
```

## 10. Bitmap.recycle 会立即回收吗

`recycle()` 会主动释放 Bitmap 持有的 native 像素内存，并把 Bitmap 标记为不可用。

但需要注意：

- 调用后再使用会报错。
- Java 对象本身仍要等 GC 回收。
- 现代 Android 中 Bitmap 像素内存管理方式随着版本变化，很多场景不需要手动 recycle。

面试可以说：

```text
recycle 释放的是 Bitmap 内部像素资源，并不等于 Java 对象立即消失。现在更多依赖生命周期和缓存管理，确认 Bitmap 不再使用时才手动 recycle，避免还在 ImageView 或缓存中使用就释放导致崩溃。
```

## 11. 图片缓存更新策略

常见策略：

- URL 变更：图片内容变了就换 URL，最简单可靠。
- key 加版本号：`url + version`。
- HTTP 缓存：ETag、Last-Modified、Cache-Control。
- 本地缓存过期时间。
- 用户主动刷新时清理对应 key。

面试表达：

```text
图片缓存更新要保证 key 能反映图片内容版本。最常见是 CDN URL 带版本或 hash；如果 URL 不变，就要结合 HTTP 缓存头、ETag 或业务版本号判断是否更新。
```

## 12. 项目里怎么说

```text
Bitmap 相关优化我会先控制解码尺寸，而不是先把原图解出来再压缩。

列表图片一般交给 Glide 这类库处理，它会做内存缓存、磁盘缓存、采样解码和生命周期绑定。

如果自己处理大图，会先 inJustDecodeBounds 获取尺寸，再计算 inSampleSize；超大长图或地图类场景会考虑 BitmapRegionDecoder 分块加载。

另外资源图要放在合适的 drawable 密度目录，否则系统会按 targetDensity/inDensity 缩放，可能导致内存放大。
```

## 13. Kotlin / Java 代码对照

### 13.1 只读取图片宽高

Kotlin：

```kotlin
val options = BitmapFactory.Options().apply {
    inJustDecodeBounds = true
}
BitmapFactory.decodeFile(path, options)
val width = options.outWidth
val height = options.outHeight
```

Java：

```java
BitmapFactory.Options options = new BitmapFactory.Options();
options.inJustDecodeBounds = true;
BitmapFactory.decodeFile(path, options);
int width = options.outWidth;
int height = options.outHeight;
```

### 13.2 采样率压缩加载

Kotlin：

```kotlin
val options = BitmapFactory.Options().apply {
    inSampleSize = 2
}
val bitmap = BitmapFactory.decodeFile(path, options)
```

Java：

```java
BitmapFactory.Options options = new BitmapFactory.Options();
options.inSampleSize = 2;
Bitmap bitmap = BitmapFactory.decodeFile(path, options);
```

### 13.3 使用 RGB_565 降低内存

Kotlin：

```kotlin
val options = BitmapFactory.Options().apply {
    inPreferredConfig = Bitmap.Config.RGB_565
}
val bitmap = BitmapFactory.decodeFile(path, options)
```

Java：

```java
BitmapFactory.Options options = new BitmapFactory.Options();
options.inPreferredConfig = Bitmap.Config.RGB_565;
Bitmap bitmap = BitmapFactory.decodeFile(path, options);
```

### 13.4 LruCache

Kotlin：

```kotlin
val memoryCache = object : LruCache<String, Bitmap>(maxSize) {
    override fun sizeOf(key: String, value: Bitmap): Int {
        return value.byteCount
    }
}
```

Java：

```java
LruCache<String, Bitmap> memoryCache =
        new LruCache<String, Bitmap>(maxSize) {
            @Override
            protected int sizeOf(String key, Bitmap value) {
                return value.getByteCount();
            }
        };
```
