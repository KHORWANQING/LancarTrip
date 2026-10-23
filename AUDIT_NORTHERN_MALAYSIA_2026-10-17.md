# LancaTrip 北马数据扩充审核清单

审核日期：2026-10-17  
范围：Kedah、Perlis、Pulau Pinang  目前仅为只读审核，未修改数据库、未运行 seed。

## 1. 当前数据库统计

| 目的地 | TourismPlace | 景点 | 餐馆 | 缺少景点坐标 | 缺少餐馆坐标 | Accommodation |
|---|---:|---:|---:|---:|---:|---:|
| Kedah | 14 | 9 | 5 | 9 | 5 | 2 |
| Perlis | 14 | 10 | 4 | 10 | 4 | 2 |
| Pulau Pinang | 54 | 44 | 10 | 12 | 5 | 7 |

当前三地共有 31 条景点和 14 条餐馆记录缺少坐标。精确重复名称检查没有发现重复，但发现以下语义重复风险：

- `Penang Peranakan Mansion` 与 `Pinang Peranakan Mansion`：应确认是否同一地点，不能新增第二条。
- `Penang State Museum` 与 `Penang State Museum @ Farquhar Street`：高度疑似同一地点。
- `Gurney Bay`、`Gurney Drive` 及相关餐饮地点：需要区分公园、道路和餐饮地点。
- `Street of Harmony` 是步行文化路线，不应与其中的单一宗教建筑合并。

## 2. 缺少坐标的现有景点

以下记录仍保留在数据库中，建议逐条以官方地址和入口点核实后补齐。当前没有把城市中心坐标当作替代值。

### Kedah

`191 Alor Setar Tower`；`353 Masjid Zahir`；`354 Muzium Negeri Kedah`；`355 Balai Besar Alor Setar`；`356 Pekan Rabu`；`357 Lembah Bujang`；`358 Rumah Kelahiran Tun Dr Mahathir`；`359 Wat Nikrodharam`；`360 Tanjung Chali`。

状态：`needs_verification`。项目中的 `PLACE_CORRECTIONS` 没有这些缺坐标记录的可复用坐标。

### Perlis

`227 Kuala Perlis Jetty and Waterfront`；`228 Gua Kelam`；`361 Wang Kelian Viewpoint`；`362 Taman Negeri Perlis`；`363 Bukit Keteri`；`364 Bukit Chabang`；`365 Bukit Jernih`；`366 Muzium Kota Kayang`；`367 Galeri Diraja Arau`；`368 Padang Besar`。

状态：`needs_verification`。组合景点、观景台和步道必须明确坐标代表入口、观景台或停车处。

### Pulau Pinang

`134 Street of Harmony`；`135 Kapitan Keling Mosque`；`136 St. George's Church Penang`；`137 Goddess of Mercy Temple`；`138 Dhammikarama Burmese Temple`；`139 Wat Chayamangkalaram`；`140 Penang Peranakan Mansion`；`141 Penang 3D Trick Art Museum`；`142 Penang Floating Mosque`；`143 Monkey Beach`；`144 Kerachut Beach and Turtle Conservation Centre`；`145 Penang Botanic Gardens Waterfall`。

状态：`needs_verification`。其中 Monkey Beach 和 Kerachut Beach 不能直接使用 Penang National Park 的坐标；需要分别确认入口或登陆点。

## 3. 缺少坐标的现有餐馆

这些餐馆仍可作为待核实资料，但不能因为名称存在就自动生成坐标或 Halal/过敏原证据。

- Kedah：`Warong Selera Kampung`、`Kedai Kopi Kim Heong`、`Nasi Lemak Ong`、`Laksa Teluk Kechai`、`Restoran Gulai 7 Kawah`。
- Perlis：`Kedai Makanan Laut Kuala Perlis`、`Restoran Nelayan Kuala Perlis`、`Laksa Kak Su`、`Warung Pokok Sawa`。
- Pulau Pinang：`Restoran Line Clear`、`Siam Road Char Kway Teow`、`Deens Maju Nasi Kandar`、`Air Itam Laksa`、`Cecil Street Market`。

Pulau Pinang 官方街头美食指南可以核对部分名称、地址和营业时间；其中 Siam Road Char Koay Teow、Wen Chang Chicken Rice Restaurant 等资料可作为后续审核来源，但仍需独立核对坐标及当前营业状态。来源：

- https://mypenang.gov.my/uploads/downloads/SFA_Penang-Street-Food_V04Sep24-EN.pdf
- https://mypenang.gov.my/uploads/downloads/PenangStreetFood-EN_V01.pdf

## 4. 新增景点候选

以下是已经被官方或州旅游机构资料提及的候选，但本阶段尚未完成“名称、地址、入口坐标、当前开放状态”四项联合核验，因此全部标记为 `needs_verification`，不应导入数据库。

### Kedah

| 候选 | 类型 | 来源 | 状态 |
|---|---|---|---|
| Muzium Padi | Museum | https://www.muziumkedah.gov.my/ | needs_verification |
| Kota Kuala Kedah | Heritage | https://pbt.kedah.gov.my/index.php/lokasi-pelancongan/ | needs_verification |
| Gunung Jerai / Jerai Geopark | Nature | https://jeraigeopark.kedah.gov.my/ | needs_verification |
| Muzium Arkeologi Lembah Bujang | Museum/Heritage | https://www.jmm.gov.my/en/lembah-bujang-archaeological-museum | needs_verification |

### Perlis

| 候选 | 类型 | 来源 | 状态 |
|---|---|---|---|
| Tasik Melati | Nature | https://tourism.perlis.gov.my/destinasi/ | needs_verification |
| Tasik Timah Tasoh | Nature | https://tourism.perlis.gov.my/destinasi/ | needs_verification |
| Taman Eko-Rimba Bukit Ayer | Nature | https://tourism.perlis.gov.my/tahun-melawat-perlis-jadi-pemangkin-industri-pelancongan/ | needs_verification |
| Arked Niaga Padang Besar | Shopping | https://tourism.perlis.gov.my/destinasi/ | needs_verification |

### Pulau Pinang

| 候选 | 类型 | 来源 | 状态 |
|---|---|---|---|
| Penang Ferry Museum | Museum/Heritage | https://mypenang.gov.my/view_itenary.php?id=THVMRHBRb2V2ODlQc3hRTEkvalB4QT09 | needs_verification |
| Penang History Gallery | Museum/Heritage | https://mypenang.gov.my/view_itenary.php?id=THVMRHBRb2V2ODlQc3hRTEkvalB4QT09 | needs_verification |
| Universiti Sains Malaysia Museum and Art Gallery | Museum/Art | https://mypenang.gov.my/view_directory.php?id=U0dzblRuSDhNREh3c0tHS3hnM091Zz09 | needs_verification |
| Penang Bird Park | Family/Nature | https://mypenang.gov.my/view_directory.php?id=U0dzblRuSDhNREh3c0tHS3hnM091Zz09 | needs_verification |
| Taman Negeri Bukit Panchor | Nature | https://mypenang.gov.my/uploads/downloads/PTM-ENG2026-1.pdf | needs_verification |

完整核实候选数量：0。上述 13 条为“来源确认存在、坐标和完整字段尚待核实”，不是可直接导入的数据。

## 5. 新增餐馆候选

### Kedah

以下名称和地址可从 Kedah Tourism Directory 取得初步资料，但还需要核对当前营业状态和坐标：

- Restoran Iman Koey Teow — Sultanah Bahiyah Highway, Taman Pandan, Alor Setar
- Restoran Mikamal — Jalan Anak Bukit, Istana Anak Bukit, Alor Setar
- Restoran Nasi Lemak Royale — 424/A, Sultan Abdul Halim Highway, Alor Setar
- Nasi Lemak Haji Ali — Jalan Seberang Perak, Taman Pesisiran Tanjung Chali, Alor Setar

来源：https://pbt.kedah.gov.my/wp-content/uploads/2024/09/KEDAH-TOURISM-DIRECTORY.pdf  
状态：`needs_verification`。没有导入 Halal 或过敏原证据。

### Perlis

- Api-Api Ikan Bakar
- Ngulang Kopitiam
- Ahli Kopi Kangar

来源：https://tourism.perlis.gov.my/artikel-gambar-destinasi-menarik-perlis-dalam-majalah-going-places/  
状态：`needs_verification`。来源提及这些地点，但没有为每条记录提供足够的标准地址和坐标，不能直接导入。

### Pulau Pinang

- Fatty Loh Chicken Rice — 21 Jalan Fettes, Tanjung Tokong
- Wen Chang Chicken Rice Restaurant — 63 Lebuh Cintra, George Town
- Pitt Street Koay Teow Th'ng — 183 Lebuh Carnarvon, George Town
- Penang Road Famous Laksa — 5 Lebuh Keng Kwee, George Town
- Macallum Street Hock Seng Rojak King — Macallum Flats, Gat Lebuh Cecil

来源：https://mypenang.gov.my/uploads/downloads/PenangStreetFood-EN_V01.pdf  
状态：`needs_verification`。这些资料不能自动推断 Halal 或 allergy-safe；之后应按现有三层筛选机制保存证据。

完整核实新餐馆数量：0。当前为来源候选，不是可直接写入数据库的记录。

## 6. 新增住宿候选

`Accommodation` 当前字段只有 `name`、`name_ms`、`destination`、`address`、`address_ms`、`estimated_nightly_price` 和 `status`，没有 `official_website`、`source_url`、坐标或住宿类型字段。因此本阶段只保存审核候选，不进入数据库。

- Kedah：Hotel Darulaman Alor Setar、Hotel Royale Signature Alor Setar。
- Perlis：Savana Hotel Kuala Perlis、T Hotel Kuala Perlis、Padang Besar Homestay Firdaus。
- Pulau Pinang：The Edison George Town、Macalister Mansion、Royale Chulan Penang、Penang Marriott Hotel。

来源和后续核验入口：

- Kedah Tourism Directory：https://www.kedah.gov.my/wp-content/uploads/2024/10/KEDAH-TOURISM-DIRECTORY.pdf
- Malaysia Hotel Supply Statistics：https://www.tourism.gov.my/files/uploads/qrcode/Malaysia-Hotel-2023-Supply-Statistics.pdf
- Penang Global Tourism guide：https://mypenang.gov.my/uploads/downloads/SFA_JalanJalanPG-V04Jun24_BM.pdf

状态：`needs_verification`。候选价格不能作为实时价格，也不能标记为可预订或有空房。

## 7. 建议的下一步

1. 先核实 31 条已有景点坐标，确认入口/地标含义后只更新 latitude 和 longitude。
2. 先处理语义重复：Penang Peranakan Mansion、Pinang Peranakan Mansion，以及两条 Penang State Museum。
3. 对新候选逐条补齐来源、标准地址、真实坐标、马来语字段和 `verification_status`。
4. 对餐馆先核实名称、地址和坐标；饮食证据另行核实，不自动生成。
5. Accommodation 需要先决定是否仅保存审核清单，或未来采用最小字段扩展；本阶段不改变模型。
6. 通过 dry-run 检查重复、目的地归类和坐标范围后，再进行小批量事务导入。
