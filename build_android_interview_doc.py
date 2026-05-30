from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


OUT = "/Users/oyh/Documents/New project/android_interview_rewrite/Android八股文理解版_截至ViewPagerFragment.docx"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_width(cell, width_dxa):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.first_child_found_in("w:tcW")
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(width_dxa))
    tc_w.set(qn("w:type"), "dxa")


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table, color="DADCE0"):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = f"w:{edge}"
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "6")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)


def add_code(doc, lines):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    for line in lines:
        run = p.add_run(line + "\n")
        run.font.name = "Consolas"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(67, 67, 67)


def add_callout(doc, title, body, fill="F6F8FA"):
    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    table.allow_autofit = False
    set_table_borders(table, "D0D7DE")
    cell = table.cell(0, 0)
    set_cell_width(cell, 9360)
    set_cell_shading(cell, fill)
    set_cell_margins(cell, 120, 160, 120, 160)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Arial"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    r.font.size = Pt(10.5)
    p2 = cell.add_paragraph(body)
    p2.paragraph_format.space_after = Pt(0)
    for run in p2.runs:
        run.font.size = Pt(10.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_kv_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.autofit = False
    table.allow_autofit = False
    set_table_borders(table)
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        set_cell_width(hdr[i], widths[i])
        set_cell_shading(hdr[i], "F1F3F4")
        set_cell_margins(hdr[i])
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)
    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            set_cell_width(cells[i], widths[i])
            set_cell_margins(cells[i])
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(text)
            r.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(3)
        p.add_run(item)


def add_numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.paragraph_format.space_after = Pt(3)
        p.add_run(item)


def setup_styles(doc):
    section = doc.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    for name, size, color, before, after in [
        ("Heading 1", 18, "111827", 14, 8),
        ("Heading 2", 14, "1F4D78", 12, 6),
        ("Heading 3", 11.5, "374151", 8, 4),
    ]:
        style = styles[name]
        style.font.name = "Arial"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    for name in ("List Bullet", "List Number"):
        style = styles[name]
        style.font.name = "Arial"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(10.2)
        style.paragraph_format.line_spacing = 1.15
        style.paragraph_format.space_after = Pt(3)


def add_header_footer(doc):
    section = doc.sections[0]
    header = section.header.paragraphs[0]
    header.text = "Android 八股文理解版｜截至 ViewPager & Fragment"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in header.runs:
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(107, 114, 128)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.text = "复习建议：先讲场景，再讲机制，最后讲项目里的取舍。"
    for run in footer.runs:
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(107, 114, 128)


def add_title(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run("Android 八股文理解版")
    r.bold = True
    r.font.name = "Arial"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    r.font.size = Pt(25)
    r.font.color.rgb = RGBColor(17, 24, 39)

    p2 = doc.add_paragraph()
    p2.paragraph_format.space_after = Pt(14)
    r2 = p2.add_run("基于《2021 初中级 Android 开发社招面试解答》重整：Activity 至 ViewPager & Fragment")
    r2.font.size = Pt(11)
    r2.font.color.rgb = RGBColor(75, 85, 99)

    add_callout(
        doc,
        "怎么用这份文档",
        "每个知识点不要先背结论，先问：它解决什么问题？不用它会出什么 bug？项目里有没有对应场景？面试回答尽量按“是什么 -> 为什么 -> 怎么用 -> 坑点”组织。",
        "EFF6FF",
    )


def chapter_activity(doc):
    doc.add_heading("1. Activity", level=1)
    add_callout(doc, "主线理解", "Activity 是一个页面容器。面试里的生命周期、启动模式、Window 关系，本质都在问：页面如何创建、显示、切换、销毁，以及它如何承载 View 树。")
    doc.add_heading("生命周期不要死背，按可见性分层", level=2)
    add_kv_table(
        doc,
        ["维度", "方法", "理解方式"],
        [
            ["创建/销毁", "onCreate / onDestroy", "页面对象从无到有、从有到无。初始化和最终释放资源通常放在这里。"],
            ["可见/不可见", "onStart / onStop", "页面是否能被用户看到。全屏新页面覆盖时，旧页面会进入 onStop。"],
            ["前台/失焦", "onResume / onPause", "页面是否能交互。透明 Activity 或 DialogActivity 盖上来时，旧页面一般只 pause，不 stop。"],
            ["异常恢复", "onSaveInstanceState", "系统回收、配置变更等异常场景保存临时 UI 状态，不等同于持久化。"],
        ],
        [1800, 2600, 4960],
    )
    doc.add_heading("启动模式的理解方式", level=2)
    add_bullets(doc, [
        "standard：每次启动都创建新实例，适合普通页面。",
        "singleTop：栈顶复用，适合通知栏重复打开当前页、搜索页这类场景。",
        "singleTask：栈内复用，并清掉其上的页面，适合首页、入口页、支付结果页等需要唯一实例的页面。",
        "singleInstance：单独任务栈，使用很少，适合强隔离的系统级页面。"
    ])
    add_code(doc, [
        "A 启动普通 B：A.onPause -> B.onCreate -> B.onStart -> B.onResume -> A.onStop",
        "A 启动透明 B：A.onPause -> B.onCreate -> B.onStart -> B.onResume，A 通常不会 onStop",
    ])
    doc.add_heading("Activity / Window / View", level=2)
    add_bullets(doc, [
        "Activity 负责生命周期和业务入口，不直接管理屏幕像素。",
        "Window 是页面的窗口抽象，常见实现是 PhoneWindow。",
        "DecorView 是 Window 持有的顶层 View，setContentView 最终是把业务布局挂到 DecorView 里。",
        "WindowManager 负责把 Window 对应的 View 添加到系统窗口体系中。"
    ])
    add_callout(doc, "面试表达", "Activity 像页面控制器，Window 像承载页面的窗口，View 是窗口里的内容树。Activity#setContentView 最终会委托给 Window，把布局添加到 DecorView 中。")


def chapter_fragment_old(doc):
    doc.add_heading("2. Fragment 基础", level=1)
    add_callout(doc, "主线理解", "Fragment 不是小 Activity，而是依附于 Activity 的 UI 和逻辑模块。它更适合做页面内的局部切换、平板适配、Tab 页和模块化 UI。")
    doc.add_heading("生命周期关键点", level=2)
    add_code(doc, [
        "onAttach -> onCreate -> onCreateView -> onViewCreated -> onStart -> onResume",
        "onPause -> onStop -> onDestroyView -> onDestroy -> onDetach",
    ])
    add_bullets(doc, [
        "onCreate 适合初始化非 View 相关数据。",
        "onCreateView / onViewCreated 适合创建和绑定 View。",
        "onDestroyView 表示视图销毁，但 Fragment 实例可能仍在，ViewBinding 要在这里置空。",
        "onDestroy 表示 Fragment 实例销毁。"
    ])
    doc.add_heading("add / replace / show-hide", level=2)
    add_kv_table(
        doc,
        ["方式", "特点", "适合场景"],
        [
            ["add + hide/show", "Fragment 实例和 View 更容易保留，切换快，但要管理重叠和状态恢复。", "底部 Tab、少量固定页面。"],
            ["replace", "本质接近 remove + add，生命周期重走更多，逻辑简单。", "页面数量少、不关心保留状态的切换。"],
            ["按 tag 查找", "进程重建后避免重复 add。", "解决 Fragment 重叠和状态恢复问题。"],
        ],
        [1700, 4800, 2860],
    )
    add_callout(doc, "常见坑", "Fragment 最大的坑不是生命周期顺序，而是 View 生命周期和 Fragment 实例生命周期不同。很多内存泄漏来自 Fragment 持有已经销毁的 View。", "FFF7ED")


def chapter_components(doc):
    doc.add_heading("3. Service / Broadcast / ContentProvider", level=1)
    add_callout(doc, "主线理解", "四大组件面试不要散着背。Activity 管页面，Service 管后台任务入口，Broadcast 管事件通知，ContentProvider 管跨进程数据暴露。")
    doc.add_heading("Service", level=2)
    add_bullets(doc, [
        "startService：启动型服务，外部不停止就会继续运行；多次 start 会多次回调 onStartCommand。",
        "bindService：绑定型服务，强调调用方和服务之间的连接，适合暴露方法、进程间通信。",
        "Service 默认仍运行在主线程，耗时任务要自己切线程。",
        "Android 8.0 之后后台服务限制更严格，长期任务通常考虑前台服务、WorkManager 或系统调度。"
    ])
    doc.add_heading("BroadcastReceiver", level=2)
    add_bullets(doc, [
        "静态注册适合接收系统级或应用未启动时也要处理的广播，但现代 Android 对隐式广播限制更多。",
        "动态注册跟随组件生命周期，更适合页面内事件监听。",
        "有序广播可以按优先级传递并被截断，普通广播更像事件分发。",
        "onReceive 执行时间要短，耗时任务应交给 Service、WorkManager 或协程任务入口。"
    ])
    doc.add_heading("ContentProvider", level=2)
    add_bullets(doc, [
        "ContentProvider 的核心价值是用统一 URI 暴露结构化数据，并天然支持跨进程访问。",
        "ContentResolver 是调用方入口，ContentObserver 用来观察数据变化。",
        "权限控制可以通过 exported、readPermission、writePermission、grantUriPermissions 等机制完成。",
        "项目里常见场景：相册、联系人、文件分享、应用间数据共享。"
    ])


def chapter_storage_ipc(doc):
    doc.add_heading("4. 数据存储与 IPC", level=1)
    doc.add_heading("数据存储", level=2)
    add_kv_table(
        doc,
        ["方式", "适合存什么", "注意点"],
        [
            ["SharedPreferences", "少量 key-value 配置。", "不适合大对象；apply 异步写磁盘，commit 同步并返回结果。"],
            ["文件", "日志、缓存、简单二进制数据。", "注意权限、路径、清理策略。"],
            ["SQLite / Room", "结构化关系数据。", "批量操作用事务；复杂查询注意索引。"],
            ["DataStore", "现代 key-value / proto 配置。", "比 SharedPreferences 更适合异步和类型安全场景。"],
        ],
        [2000, 3300, 4060],
    )
    doc.add_heading("IPC", level=2)
    add_callout(doc, "为什么需要 IPC", "Android 应用可以有多个进程，进程间内存隔离。一个进程不能直接访问另一个进程的对象，所以需要 Binder、AIDL、ContentProvider、Messenger、Socket 等通信方式。")
    add_bullets(doc, [
        "Binder 是 Android 最核心的 IPC 机制，系统服务、四大组件通信大量依赖它。",
        "AIDL 适合多进程方法调用，底层仍是 Binder。",
        "Parcelable 更适合 Android IPC，性能通常优于 Serializable。",
        "Bundle 传对象必须序列化，本质是跨进程或跨组件边界时不能传普通对象引用。"
    ])
    add_callout(doc, "面试表达", "Binder 可以理解成 Android 提供的高性能跨进程调用通道。客户端拿到代理对象，调用方法时由 Binder 驱动把数据传给服务端，服务端执行后再把结果返回。")


def chapter_view(doc):
    doc.add_heading("5. View 体系", level=1)
    add_callout(doc, "主线理解", "View 面试题围绕三条线：怎么量、怎么摆、怎么画；怎么接收事件；怎么触发下一帧刷新。")
    doc.add_heading("绘制流程", level=2)
    add_code(doc, [
        "measure：测量自己和子 View 的尺寸",
        "layout：确定自己和子 View 的位置",
        "draw：按 background -> onDraw -> dispatchDraw -> foreground 顺序绘制",
    ])
    add_bullets(doc, [
        "MeasureSpec 由父容器的限制和子 View 的 LayoutParams 共同决定。",
        "自定义 View 支持 wrap_content 时，要在 AT_MOST 模式下给出默认期望尺寸。",
        "onCreate 里拿不到宽高，是因为还没有完成 measure/layout。可用 view.post、ViewTreeObserver 或 onWindowFocusChanged。"
    ])
    doc.add_heading("刷新相关", level=2)
    add_kv_table(
        doc,
        ["方法", "触发什么", "典型场景"],
        [
            ["invalidate", "只请求重绘 draw。", "尺寸不变，只是颜色、进度、文字等内容变化。"],
            ["postInvalidate", "切到主线程请求重绘。", "子线程更新绘制数据后通知刷新。"],
            ["requestLayout", "请求重新 measure/layout，通常也会触发 draw。", "尺寸、位置、布局参数变化。"],
        ],
        [2200, 3000, 4160],
    )
    doc.add_heading("SurfaceView / TextureView", level=2)
    add_bullets(doc, [
        "普通 View 在主线程 View 树中绘制，适合常规 UI。",
        "SurfaceView 拥有独立 Surface，适合视频、相机、游戏等高频绘制，可在子线程绘制。",
        "TextureView 也适合视频/相机预览，但作为普通 View 参与变换、动画和层级合成，灵活性更好。"
    ])


def chapter_events(doc):
    doc.add_heading("6. View 事件分发", level=1)
    add_callout(doc, "主线理解", "事件分发只问一件事：这次触摸事件最终由谁处理？父容器负责分发和拦截，子 View 负责消费，DOWN 决定后续事件链。")
    add_code(doc, [
        "Activity.dispatchTouchEvent",
        " -> Window / DecorView",
        " -> ViewGroup.dispatchTouchEvent",
        " -> ViewGroup.onInterceptTouchEvent",
        " -> child.dispatchTouchEvent",
        " -> View.onTouchEvent",
    ])
    add_bullets(doc, [
        "dispatchTouchEvent：分发事件，决定事件往哪里走。",
        "onInterceptTouchEvent：ViewGroup 独有，决定是否拦截子 View。",
        "onTouchEvent：消费事件，返回 true 表示自己处理。",
        "如果 ACTION_DOWN 没有人消费，后续 MOVE/UP 通常不会再给这条链路。",
        "OnTouchListener 优先于 View.onTouchEvent；如果 onTouch 返回 true，OnClickListener 通常不会触发。"
    ])
    doc.add_heading("滑动冲突", level=2)
    add_bullets(doc, [
        "外部拦截法：父 ViewGroup 在 onInterceptTouchEvent 里根据方向、距离、业务状态决定是否拦截。",
        "内部拦截法：子 View 先 requestDisallowInterceptTouchEvent(true)，需要父容器处理时再放开。",
        "项目回答最好带例子：ViewPager 嵌套 RecyclerView、横向轮播嵌套竖向列表、地图控件嵌套滑动容器。"
    ])


def chapter_recycler(doc):
    doc.add_heading("7. RecyclerView", level=1)
    add_callout(doc, "主线理解", "RecyclerView 的核心是复用 ViewHolder。滑出屏幕的 item 不销毁，新 item 进来时优先拿旧 ViewHolder 重新绑定数据。")
    doc.add_heading("多级缓存", level=2)
    add_kv_table(
        doc,
        ["缓存层", "作用", "会不会重新 bind"],
        [
            ["mAttachedScrap / mChangedScrap", "布局过程中的临时缓存，处理预布局、change 动画等。", "很多情况下不需要。"],
            ["mCachedViews", "刚滑出屏幕的 ViewHolder，保留 position。", "短距离滑回通常不需要。"],
            ["mViewCacheExtension", "开发者自定义缓存扩展，实际项目少用。", "由自定义逻辑决定。"],
            ["RecycledViewPool", "按 viewType 保存彻底回收的 ViewHolder，可跨 RecyclerView 共享。", "通常需要 onBindViewHolder。"],
        ],
        [2600, 4800, 1960],
    )
    doc.add_heading("滑动复用流程", level=2)
    add_numbered(doc, [
        "LayoutManager 判断哪些 item 离开可见区域，哪些 position 需要进入屏幕。",
        "离屏 ViewHolder 先进入缓存，缓存放不下再进 RecycledViewPool。",
        "新 position 需要显示时，RecyclerView 按缓存层级查找可复用 ViewHolder。",
        "找到相同 viewType 的 holder 就复用并绑定数据；找不到才 onCreateViewHolder。"
    ])
    doc.add_heading("预布局与动画", level=2)
    add_callout(doc, "为什么要预布局", "ItemAnimator 需要知道 item 变化前和变化后的位置。预布局相当于先记录变化前快照，实际布局再记录变化后快照，之后比较两份信息来执行 add、remove、move、change 动画。")
    add_code(doc, [
        "删除 B：pre-layout 看到 A B C",
        "最终布局：post-layout 看到 A C",
        "动画系统据此知道 B 要消失，C 要移动到 B 的位置",
    ])
    doc.add_heading("ListView 对比 RecyclerView", level=2)
    add_bullets(doc, [
        "ListView 主要支持纵向列表；RecyclerView 通过 LayoutManager 支持线性、网格、瀑布流和自定义布局。",
        "ListView 复用 convertView；RecyclerView 强制 ViewHolder 模式，缓存层级更细。",
        "RecyclerView 原生支持 notifyItemChanged/Inserted/Removed/Moved 和 payload 局部刷新。",
        "RecyclerView 把动画、分割线、布局都拆成可插拔组件：ItemAnimator、ItemDecoration、LayoutManager。"
    ])


def chapter_viewpager(doc):
    doc.add_heading("8. ViewPager & Fragment", level=1)
    add_callout(doc, "主线理解", "ViewPager + Fragment 面试重点不是 API 名字，而是 Fragment 在页面切换时到底销毁到哪一层，以及如何通信、懒加载、避免状态丢失。")
    doc.add_heading("Fragment 生命周期结合 Activity", level=2)
    add_bullets(doc, [
        "Activity 是宿主，Fragment 生命周期受宿主生命周期影响。",
        "Fragment 有自己的 View 生命周期，所以 onDestroyView 后不能再持有 ViewBinding 或 View 引用。",
        "ViewPager 会缓存相邻页面，页面不可见不代表 Fragment 一定销毁。"
    ])
    doc.add_heading("通信方式", level=2)
    add_kv_table(
        doc,
        ["通信对象", "推荐方式", "说明"],
        [
            ["Activity -> Fragment", "直接调用公开方法、共享 ViewModel、FragmentResult", "简单场景可直接找 Fragment；复杂状态推荐 ViewModel。"],
            ["Fragment -> Activity", "接口回调、共享 ViewModel", "接口回调经典但耦合稍高；ViewModel 更适合状态共享。"],
            ["Fragment -> Fragment", "共享 ViewModel、FragmentResult API", "避免两个 Fragment 直接互相持有引用。"],
        ],
        [2200, 3000, 4160],
    )
    doc.add_heading("为什么用 setArguments", level=2)
    add_bullets(doc, [
        "Fragment 可能被系统销毁后重建，空构造 + arguments 更容易恢复参数。",
        "直接用构造函数传参，进程重建时系统无法知道怎么重新创建这个 Fragment。",
        "arguments 适合传初始化参数；运行中共享状态更适合 ViewModel 或 FragmentResult。"
    ])
    doc.add_heading("FragmentPagerAdapter / FragmentStatePagerAdapter", level=2)
    add_kv_table(
        doc,
        ["Adapter", "机制", "适合场景"],
        [
            ["FragmentPagerAdapter", "保留 Fragment 实例，页面多时更占内存；旧 API 已不推荐新项目使用。", "少量固定 Tab。"],
            ["FragmentStatePagerAdapter", "页面不可见较久时销毁 Fragment 实例，只保存状态。", "页面多、动态页面、内存敏感。"],
            ["FragmentStateAdapter", "ViewPager2 使用的 Adapter，基于 RecyclerView。", "新项目优先 ViewPager2。"],
        ],
        [2600, 4200, 2560],
    )
    doc.add_heading("懒加载", level=2)
    add_bullets(doc, [
        "老方案常用 setUserVisibleHint，但它已经不适合现代 Fragment 生命周期。",
        "AndroidX 后可以通过 BEHAVIOR_RESUME_ONLY_CURRENT_FRAGMENT 让只有当前页处于 RESUMED。",
        "更现代的思路是在 onResume 或生命周期感知收集里加载当前页数据，避免不可见页面提前请求。"
    ])
    doc.add_heading("ViewPager2 对比 ViewPager", level=2)
    add_bullets(doc, [
        "ViewPager2 基于 RecyclerView，天然支持竖向滑动、RTL、DiffUtil 思路和更好的复用机制。",
        "ViewPager2 使用 FragmentStateAdapter，而不是旧的 FragmentPagerAdapter。",
        "页面变化监听从 addOnPageChangeListener 变成 registerOnPageChangeCallback。",
        "新项目优先 ViewPager2；老项目维护时再理解 ViewPager 的历史 API。"
    ])
    add_callout(doc, "项目表达", "如果项目里做首页 Tab，可以说：少量固定 Tab 以前常用 ViewPager + FragmentPagerAdapter；现在新项目更推荐 ViewPager2 + FragmentStateAdapter，配合共享 ViewModel 做跨页面状态共享。", "F0FDF4")


def add_review_plan(doc):
    doc.add_heading("9. 两年经验的复习路线", level=1)
    add_bullets(doc, [
        "第一层：能讲清组件生命周期和基本使用，不混淆概念。",
        "第二层：能讲清背后的机制，比如 View 绘制、事件分发、RecyclerView 复用。",
        "第三层：能结合项目说取舍，比如为什么用 ViewModel、为什么用 ViewPager2、列表卡顿怎么排查。",
        "第四层：准备一两个线上问题故事：ANR、内存泄漏、列表错乱、启动慢、WebView 白屏等。"
    ])
    add_callout(doc, "每天怎么学", "一天不要刷太多题。选 3 到 5 个知识点，先看原答案，再关掉答案用自己的话复述，最后补一句“项目里我会怎么用”。这比连续看几十页更有效。")


def add_sources(doc):
    doc.add_heading("资料更新提醒", level=1)
    add_bullets(doc, [
        "原 PDF 是 2021 年资料，基础机制仍有价值，但部分 API 和推荐实践需要结合 AndroidX 与现代 Jetpack 更新。",
        "FragmentPagerAdapter / FragmentStatePagerAdapter 属于旧 ViewPager 体系，新项目优先 ViewPager2 + FragmentStateAdapter。",
        "Fragment 通信现代方案可关注 Fragment Result API、共享 ViewModel、Navigation 组件参数传递。",
        "后台任务不要只背 Service 保活，现代 Android 对后台执行限制更严格，应结合 Foreground Service、WorkManager、JobScheduler 等方案回答。"
    ])
    doc.add_heading("参考链接", level=2)
    add_bullets(doc, [
        "Android Developers：FragmentPagerAdapter API，官方标记 deprecated，并建议迁移到 ViewPager2 + FragmentStateAdapter。",
        "Android Developers：Migrate from ViewPager to ViewPager2，说明 ViewPager2 基于 RecyclerView、支持竖向滑动，并持续获得支持。",
        "Android Developers：FragmentStateAdapter API，说明 ViewPager2 中 Fragment 与 RecyclerView 复用容器的关系。"
    ])


def main():
    doc = Document()
    setup_styles(doc)
    add_header_footer(doc)
    add_title(doc)
    chapter_activity(doc)
    chapter_fragment_old(doc)
    chapter_components(doc)
    chapter_storage_ipc(doc)
    chapter_view(doc)
    chapter_events(doc)
    chapter_recycler(doc)
    chapter_viewpager(doc)
    add_review_plan(doc)
    add_sources(doc)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
