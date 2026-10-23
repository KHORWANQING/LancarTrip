# Dry-run 坐标更新报告（2026-10-17）

本报告只列出将要更新的 `TourismPlace.latitude` 和 `TourismPlace.longitude`。未执行数据库写入时的字段变更。

## 更新前检查

- CSV 来源：`data/review_batches/northern_existing_attractions_coordinates.csv`
- 筛选条件：`verification_status=verified` 且 `proposed_action=review_then_update_coordinates`
- 符合记录：21 条
- `Penang Botanic Gardens Waterfall` 不在更新清单中
- 所有 `place_id` 均存在，`place_name` 与 `destination` 均与数据库一致
- 新坐标均在有效经纬度范围内，且清单内没有重复的新坐标
- 更新范围：仅 `latitude`、`longitude`

## 预期更新

| place_id | 景点 | 地区 | 旧 latitude | 旧 longitude | 新 latitude | 新 longitude |
|---:|---|---|---|---|---:|---:|
| 191 | Alor Setar Tower | Kedah | NULL | NULL | 6.1245 | 100.3675 |
| 353 | Masjid Zahir | Kedah | NULL | NULL | 6.12026 | 100.3651 |
| 355 | Balai Besar Alor Setar | Kedah | NULL | NULL | 6.11997 | 100.36619 |
| 356 | Pekan Rabu | Kedah | NULL | NULL | 6.11695 | 100.36719 |
| 359 | Wat Nikrodharam | Kedah | NULL | NULL | 6.12545 | 100.37167 |
| 227 | Kuala Perlis Jetty and Waterfront | Perlis | NULL | NULL | 6.39813 | 100.12742 |
| 228 | Gua Kelam | Perlis | NULL | NULL | 6.648889 | 100.202222 |
| 361 | Wang Kelian Viewpoint | Perlis | NULL | NULL | 6.66566 | 100.20117 |
| 362 | Taman Negeri Perlis | Perlis | NULL | NULL | 6.697 | 100.1901 |
| 363 | Bukit Keteri | Perlis | NULL | NULL | 6.5187484 | 100.2633132 |
| 364 | Bukit Chabang | Perlis | NULL | NULL | 6.60191 | 100.2549 |
| 365 | Bukit Jernih | Perlis | NULL | NULL | 6.5437 | 100.2652 |
| 366 | Muzium Kota Kayang | Perlis | NULL | NULL | 6.41579 | 100.14878 |
| 135 | Kapitan Keling Mosque | Pulau Pinang | NULL | NULL | 5.416818 | 100.337528 |
| 136 | St. George's Church Penang | Pulau Pinang | NULL | NULL | 5.42 | 100.339648 |
| 137 | Goddess of Mercy Temple | Pulau Pinang | NULL | NULL | 5.41845 | 100.3388 |
| 138 | Dhammikarama Burmese Temple | Pulau Pinang | NULL | NULL | 5.43102 | 100.31442 |
| 139 | Wat Chayamangkalaram | Pulau Pinang | NULL | NULL | 5.43173 | 100.31339 |
| 141 | Penang 3D Trick Art Museum | Pulau Pinang | NULL | NULL | 5.41982 | 100.340554 |
| 142 | Penang Floating Mosque | Pulau Pinang | NULL | NULL | 5.468913 | 100.279224 |
| 144 | Kerachut Beach and Turtle Conservation Centre | Pulau Pinang | NULL | NULL | 5.45119 | 100.18305 |

## 执行条件

只有在备份、完整性检查和逐条身份核对全部通过后，才允许在单一事务中更新这 21 条记录。任一目标不匹配时应整体回滚。
