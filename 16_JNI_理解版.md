# 16 JNI 理解版

> 对应 PDF：第 106 页，`JNI` 章节。
>
> JNI 面试重点是：Java/Kotlin 如何调用 native，native 如何回调 Java，so 如何加载，静态注册和动态注册有什么区别，以及为什么 JNI 容易出 crash。

## 1. 对 JNI 是否了解

JNI = Java Native Interface。

它让 Java/Kotlin 代码可以调用 C/C++ 代码，也让 C/C++ 可以回调 Java 方法。

常见场景：

- 音视频编解码。
- 图像处理。
- 加密/签名。
- 复用 C/C++ 库。
- 性能敏感计算。
- 和底层系统能力交互。

基本调用链：

```text
Kotlin/Java native 方法声明
System.loadLibrary 加载 so
JNI 找到对应 native 函数
C/C++ 执行
返回结果给 Java/Kotlin
```

示例：

```kotlin
external fun stringFromNative(): String

companion object {
    init {
        System.loadLibrary("native-lib")
    }
}
```

native：

```cpp
extern "C"
JNIEXPORT jstring JNICALL
Java_com_example_NativeBridge_stringFromNative(JNIEnv* env, jobject thiz) {
    return env->NewStringUTF("hello");
}
```

## 2. 如何加载 NDK 库

常用：

```kotlin
System.loadLibrary("native-lib")
```

它会加载：

```text
libnative-lib.so
```

注意：

- 不用写 `lib` 前缀。
- 不用写 `.so` 后缀。
- so 要放在对应 ABI 目录，例如 `arm64-v8a`。

ABI 常见：

- `armeabi-v7a`
- `arm64-v8a`
- `x86`
- `x86_64`

上线时要注意：

- so 体积。
- ABI 兼容。
- 32/64 位支持。
- so 找不到会 `UnsatisfiedLinkError`。

## 3. Native 函数注册方式

### 3.1 静态注册

静态注册通过函数名匹配：

```text
Java_包名_类名_方法名
```

优点：

- 简单直观。
- 小 demo 方便。

缺点：

- 函数名很长。
- 包名/类名/方法改动会影响 native。
- 首次查找有一定成本。

### 3.2 动态注册

动态注册通常在 `JNI_OnLoad` 中完成：

```cpp
static JNINativeMethod methods[] = {
    {"stringFromNative", "()Ljava/lang/String;", (void*) stringFromNative}
};

JNIEXPORT jint JNI_OnLoad(JavaVM* vm, void*) {
    JNIEnv* env = nullptr;
    vm->GetEnv((void**)&env, JNI_VERSION_1_6);
    jclass clazz = env->FindClass("com/example/NativeBridge");
    env->RegisterNatives(clazz, methods, 1);
    return JNI_VERSION_1_6;
}
```

优点：

- native 函数名可以自定义。
- 映射关系清晰。
- 更适合大型项目。

缺点：

- 签名写错容易崩。
- 注册逻辑更复杂。

## 4. JNI 中常见坑

### 4.1 局部引用过多

JNI 局部引用有上限。循环里创建大量 `jobject/jstring` 不释放，可能溢出。

处理：

```cpp
env->DeleteLocalRef(obj);
```

### 4.2 线程附加问题

native 自己创建的线程不能直接使用 Java 线程里的 `JNIEnv*`。

需要：

```cpp
vm->AttachCurrentThread(&env, nullptr);
// use env
vm->DetachCurrentThread();
```

`JNIEnv*` 是线程相关的，不能跨线程缓存使用。

### 4.3 字符串和数组释放

例如：

```cpp
const char* chars = env->GetStringUTFChars(str, nullptr);
// use chars
env->ReleaseStringUTFChars(str, chars);
```

否则可能泄漏。

### 4.4 native crash

JNI 崩溃常见原因：

- 空指针。
- 数组越界。
- 使用已释放内存。
- 方法签名错误。
- 跨线程使用 JNIEnv。
- 局部引用表溢出。

定位：

- tombstone。
- logcat signal。
- ndk-stack。
- addr2line。
- 符号表还原。

## 5. 用 JNI 做过什么功能，怎么说

可以按这个模板：

```text
我在项目里主要把 JNI 用在 xxx 场景，比如图片处理/加密/音视频。

Java 层声明 native 方法并加载 so，native 层通过动态注册绑定方法。

数据传递上，简单类型直接传，复杂对象尽量转成 byteArray 或明确字段，避免频繁跨 JNI 调用。

稳定性上会注意线程 Attach/Detach、局部引用释放、异常检查和 native crash 符号化。
```

## 6. JNI 面试最终总结

```text
JNI 是 Java/Kotlin 和 C/C++ 交互的桥。

so 通过 System.loadLibrary 加载，native 方法可以静态注册，也可以在 JNI_OnLoad 中动态注册。

静态注册简单但函数名长，动态注册更适合大型项目。

JNI 开发要特别注意 JNIEnv 不能跨线程使用、局部引用释放、字符串数组释放和 native crash 定位。
```

## 7. Kotlin / Java 代码对照

### 7.1 声明 native 方法并加载 so

Kotlin：

```kotlin
class NativeBridge {
    external fun stringFromNative(): String

    companion object {
        init {
            System.loadLibrary("native-lib")
        }
    }
}
```

Java：

```java
public class NativeBridge {
    static {
        System.loadLibrary("native-lib");
    }

    public native String stringFromNative();
}
```

### 7.2 C++ 静态注册函数名差异

Kotlin 和 Java 最终都会生成 JVM 方法，native 静态注册写法类似：

```cpp
extern "C"
JNIEXPORT jstring JNICALL
Java_com_example_NativeBridge_stringFromNative(JNIEnv* env, jobject thiz) {
    return env->NewStringUTF("hello");
}
```

区别主要在上层声明语法不同，JNI 层本质仍是 Java 虚拟机方法签名。
