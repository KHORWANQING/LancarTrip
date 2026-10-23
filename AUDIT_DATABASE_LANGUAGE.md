# LancaTrip 数据库语言审计

审计日期：2026-10-17

## 范围与实际读取字段

本次检查 `TourismPlace`（445 条 active 记录）和 `Accommodation`（63 条 active 记录）的用户可见文本。现有页面在马来语界面主要读取：

- 景点：`place_name_ms`、`category_ms`、`description_ms`、`address_ms`、`operating_hours_ms`、`entrance_fee_ms`，缺少本地化值时使用原字段。
- 餐饮行程卡片：使用地点的本地化名称和营业时间字段。
- 住宿：`name`、`name_ms`、`address`、`address_ms`；正式住宿名称和官方地址应保留原写法。

## 检查结果

- TourismPlace：445 条 active 记录。
- Accommodation：63 条 active 记录。
- TourismPlace 的 `place_name_ms`、`category_ms`、`address_ms`、`description_ms`、`operating_hours_ms` 均有 445 条非空值。
- TourismPlace 的 `entrance_fee_ms` 有 316 条非空值；129 条没有门票资料。这表示费用未知，不是语言缺失，不应编造文字或价格。
- Accommodation 的 `name_ms` 和 `address_ms` 均有 63 条非空值。
- 在上述活动记录的文本字段中，没有检测到中文字符；因此本次没有发现需要立即清除的中文记录或可能影响系统识别的中文字段。

## 名称、地址与系统字段处理原则

- 景点、餐馆及住宿的正式名称可以保留英语或官方写法，不应为了语言统一而随意翻译。
- 地址保留官方写法；不把地址当作需要机器翻译的描述字段。
- `id`、`destination`、`category`、`status`、关联字段及其他程序判断字段不应翻译或改名。
- `place_name` 与 `place_name_ms`、`description` 与 `description_ms` 等双语字段应保持对应关系，页面按语言选择字段。

## 需要后续人工复核的内容

本次没有发现中文内容，也没有自动改写任何文本。虽然本地化描述字段目前都有值，但“有值”不等于每段文字都已达到自然、准确的马来语水平；如需进一步润色，应另行生成逐条中英文/马来文对照清单，经人工审核后再改写。

## 结论

本阶段只执行坐标增量更新；语言审计为只读报告。没有修改 TourismPlace 或 Accommodation 的文字、名称、地址、分类、目的地或系统字段。
