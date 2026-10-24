"""Additional Malaysia attractions curated from official tourism listings.

Opening hours and admission prices are intentionally omitted here because they
change frequently.  The seed importer supplies safe defaults and remains
idempotent by attraction name.
"""


def _place(name, destination, category, address, description):
    return {
        "place_name": name,
        "destination": destination,
        "category": category,
        "category_ms": "",
        "address": address,
        "operating_hours": "Check official operator website",
        "operating_hours_ms": "",
        "description": description,
        "description_ms": "",
        "estimated_visit_duration": "1-3 hours",
        "entrance_fee": "Varies; check official operator",
        "entrance_fee_ms": "",
    }


def _place_ms(name, destination, category, name_ms, category_ms, address, description_ms, address_ms=None):
    """Create a curated attraction with Malay user-facing fields."""
    item = _place(name, destination, category, address, description_ms)
    item.update({
        "place_name_ms": name_ms,
        "category_ms": category_ms,
        "address_ms": address_ms or address,
        "description_ms": description_ms,
    })
    return item


ADDITIONAL_PLACES = [
    # Kuala Lumpur and the Klang Valley
    _place("Kuala Lumpur City Centre Park", "Kuala Lumpur", "Nature", "KLCC, Kuala Lumpur", "Landscaped city park beside the Petronas Twin Towers, with fountains and skyline views."),
    _place("Saloma Link", "Kuala Lumpur", "Heritage", "Kampung Baru–KLCC, Kuala Lumpur", "Illuminated pedestrian bridge linking Kampung Baru and KLCC."),
    _place("Thean Hou Temple", "Kuala Lumpur", "Heritage", "65 Persiaran Endah, Kuala Lumpur", "Large hilltop Chinese temple known for its architecture, lanterns, and city views."),
    _place("Islamic Arts Museum Malaysia", "Kuala Lumpur", "Museum", "Jalan Lembah Perdana, Kuala Lumpur", "Museum with galleries of Islamic art, manuscripts, textiles, jewellery, and architecture."),
    _place("Royal Malaysia Police Museum", "Kuala Lumpur", "Museum", "Jalan Perdana, Kuala Lumpur", "Museum tracing the history and equipment of Malaysia's police force."),
    _place("National Planetarium", "Kuala Lumpur", "Museum", "Lake Gardens, Kuala Lumpur", "Space and astronomy centre with a dome theatre and educational exhibits."),
    _place("Kuala Lumpur Butterfly Park", "Kuala Lumpur", "Nature", "Jalan Cenderasari, Kuala Lumpur", "Rainforest-style enclosure displaying free-flying tropical butterflies."),
    _place("Kuala Lumpur Deer Park", "Kuala Lumpur", "Nature", "Lake Gardens, Kuala Lumpur", "Green park where visitors can see deer in a landscaped setting."),
    _place("Titiwangsa Lake Gardens", "Kuala Lumpur", "Nature", "Jalan Tun Razak, Kuala Lumpur", "Large urban recreational lake with walking paths and views toward the city skyline."),
    _place("Royal Selangor Visitor Centre", "Kuala Lumpur", "Museum", "Setapak, Kuala Lumpur", "Pewter gallery and factory tour explaining Royal Selangor craftsmanship."),
    _place("National Textile Museum", "Kuala Lumpur", "Museum", "Jalan Sultan Hishamuddin, Kuala Lumpur", "Museum presenting Malaysian textiles, weaving, embroidery, and traditional dress."),
    _place("Muzium Telekom", "Kuala Lumpur", "Museum", "Jalan Raja Chulan, Kuala Lumpur", "Interactive museum about the development of telecommunications in Malaysia."),
    _place("Merdeka 118 Park and Viewpoint", "Kuala Lumpur", "Heritage", "Bandar Merdeka, Kuala Lumpur", "Landmark precinct surrounding Merdeka 118; access to buildings and observation facilities is controlled."),
    _place("Sunway Lagoon", "Selangor", "Theme Park", "Bandar Sunway, Selangor", "Multi-zone theme park with water rides, amusement rides, wildlife, and extreme activities."),
    _place("i-City Shah Alam", "Selangor", "Theme Park", "i-City, Shah Alam, Selangor", "Technology-themed leisure precinct with illuminated gardens, rides, and indoor attractions."),
    _place("National Botanic Gardens Shah Alam", "Selangor", "Nature", "Bukit Cahaya Seri Alam, Shah Alam, Selangor", "Large botanical and recreational park with gardens, lakes, and cycling routes."),
    _place("Kuala Selangor Nature Park", "Selangor", "Nature", "Kuala Selangor, Selangor", "Mangrove and wetland reserve known for birdwatching and firefly habitats nearby."),
    _place("Kuala Selangor Fireflies Park", "Selangor", "Nature", "Kampung Kuantan, Kuala Selangor", "Night river-boat experience observing fireflies in mangrove trees."),

    # Pulau Pinang
    _place("Street of Harmony", "Pulau Pinang", "Heritage", "Jalan Masjid Kapitan Keling, George Town, Pulau Pinang", "Walkable heritage corridor with major Muslim, Christian, Hindu, and Chinese places of worship."),
    _place("Kapitan Keling Mosque", "Pulau Pinang", "Heritage", "14 Jalan Buckingham, George Town, Pulau Pinang", "Historic mosque and an important landmark along George Town's Street of Harmony."),
    _place("St. George's Church Penang", "Pulau Pinang", "Heritage", "Lebuh Farquhar, George Town, Pulau Pinang", "Historic Anglican church and one of the oldest purpose-built churches in Southeast Asia."),
    _place("Goddess of Mercy Temple", "Pulau Pinang", "Heritage", "Jalan Masjid Kapitan Keling, George Town, Pulau Pinang", "Historic Taoist and Buddhist temple known locally as Kuan Yin Teng."),
    _place("Dhammikarama Burmese Temple", "Pulau Pinang", "Heritage", "Lorong Burma, George Town, Pulau Pinang", "Burmese Buddhist temple with gilded religious art and a quiet compound."),
    _place("Wat Chayamangkalaram", "Pulau Pinang", "Heritage", "Lorong Burma, George Town, Pulau Pinang", "Thai Buddhist temple famous for its large reclining Buddha."),
    _place("Penang Peranakan Mansion", "Pulau Pinang", "Museum", "29 Church Street, George Town, Pulau Pinang", "Restored mansion displaying Peranakan furniture, costumes, and household culture."),
    _place("Penang 3D Trick Art Museum", "Pulau Pinang", "Museum", "Lebuh Penang, George Town, Pulau Pinang", "Interactive museum with three-dimensional murals and optical illusion scenes."),
    _place("Penang Floating Mosque", "Pulau Pinang", "Heritage", "Tanjung Bungah, Pulau Pinang", "Seafront mosque whose stilts create a floating appearance at high tide."),
    _place("Monkey Beach", "Pulau Pinang", "Nature", "Penang National Park, Teluk Bahang, Pulau Pinang", "Forest-backed beach reached by trail or boat from Penang National Park."),
    _place("Kerachut Beach and Turtle Conservation Centre", "Pulau Pinang", "Nature", "Penang National Park, Pulau Pinang", "Remote beach and conservation area associated with the Penang National Park turtle centre."),
    _place("Penang Botanic Gardens Waterfall", "Pulau Pinang", "Nature", "Jalan Kebun Bunga, George Town, Pulau Pinang", "Historic gardens with rainforest plant collections and landscaped walking paths."),
    _place("Gurney Bay", "Pulau Pinang", "Nature", "Persiaran Gurney, George Town, Pulau Pinang", "Seafront public park and promenade with views across the channel."),

    # Melaka
    _place("Baba & Nyonya Heritage Museum", "Melaka", "Museum", "48-50 Jalan Tun Tan Cheng Lock, Melaka", "Three restored shophouses presenting Peranakan family life and architecture."),
    _place("Cheng Hoon Teng Temple", "Melaka", "Heritage", "25 Jalan Toong, Melaka", "Historic Chinese temple complex in the old town and a major architectural landmark."),
    _place("Kampung Kling Mosque", "Melaka", "Heritage", "Jalan Tukang Emas, Melaka", "Early mosque combining Sumatran, Indian, Chinese, and Sumatran architectural influences."),
    _place("Melaka River Cruise", "Melaka", "Nature", "Jeti Muara, Melaka", "Sightseeing boat ride passing historic buildings, murals, bridges, and riverside districts."),
    _place("Melaka Straits Mosque", "Melaka", "Heritage", "Pulau Melaka, Melaka", "Seafront mosque known for its minaret and views over the Straits of Melaka."),
    _place("Maritime Museum of Melaka", "Melaka", "Museum", "Jalan Quayside, Melaka", "Museum housed in a replica Portuguese ship explaining Melaka's maritime history."),
    _place("Encore Melaka", "Melaka", "Arts", "Kota Melaka, Melaka", "Large theatre venue presenting multimedia performances about Melaka's history and communities."),
    _place("Melaka River Walk", "Melaka", "Heritage", "Melaka city centre", "Riverside walking route with restored shophouses, cafes, murals, and bridges."),
    _place("Hang Tuah Centre", "Melaka", "Heritage", "Kampung Duyong, Melaka", "Cultural complex associated with the Malay epic hero Hang Tuah."),
    _place("Klebang Beach", "Melaka", "Nature", "Klebang, Melaka", "Broad coastal beach known for sunset walks and nearby coconut-shake stalls."),

    # Cameron Highlands
    _place("Cameron Valley Tea House", "Cameron Highlands", "Nature", "Batu 34, Jalan Besar, Cameron Highlands", "Tea estate viewpoint with tea tasting and plantation scenery."),
    _place("MARDI Agro Technology Park", "Cameron Highlands", "Nature", "Tanah Rata, Cameron Highlands", "Agricultural research and demonstration park with themed gardens and crop plots."),
    _place("Cameron Highlands Butterfly Garden", "Cameron Highlands", "Nature", "Kea Farm, Brinchang, Cameron Highlands", "Small tropical garden displaying butterflies, insects, and other local fauna."),
    _place("Cameron Highlands Bee Farm", "Cameron Highlands", "Nature", "Brinchang, Cameron Highlands", "Educational honey-bee attraction with gardens and local honey products."),
    _place("Raju's Hill Strawberry Farm", "Cameron Highlands", "Nature", "Kea Farm, Brinchang, Cameron Highlands", "Strawberry farm offering farm visits and seasonal picking activities."),
    _place("Robinson Falls", "Cameron Highlands", "Nature", "Tanah Rata, Cameron Highlands", "Short jungle trail leading to a waterfall outside Tanah Rata."),
    _place("Lata Iskandar Waterfall", "Cameron Highlands", "Nature", "Jalan Tapah-Cameron Highlands, Perak", "Roadside rainforest waterfall and rest stop on the approach to the highlands."),
    _place("Mount Brinchang Viewpoint", "Cameron Highlands", "Nature", "Brinchang, Cameron Highlands", "High-elevation viewpoint near the tea plantations and Mossy Forest."),

    # Perak
    _place("Kek Lok Tong Cave Temple", "Ipoh", "Heritage", "Gunung Rapat, Ipoh, Perak", "Cave temple with Buddhist statues, limestone chambers, and a landscaped rear garden."),
    _place("Perak Cave Temple", "Ipoh", "Heritage", "Taman Ipoh, Ipoh, Perak", "Limestone cave temple with murals, religious figures, and views from the hill."),
    _place("Sam Poh Tong Temple", "Ipoh", "Heritage", "Gunung Rapat, Ipoh, Perak", "Historic Buddhist cave temple with gardens and a tortoise pond."),
    _place("Ipoh Old Town", "Ipoh", "Heritage", "Old Town, Ipoh, Perak", "Walkable heritage district with colonial buildings, murals, cafes, and traditional shops."),
    _place("Han Chin Pet Soo", "Ipoh", "Museum", "18 Jalan Bijeh Timah, Ipoh, Perak", "Museum documenting the history of Hakka tin miners and the local Chinese community."),
    _place("Concubine Lane", "Ipoh", "Heritage", "Lorong Panglima, Ipoh, Perak", "Narrow historic lane with restored shophouses, food, and souvenir shops."),
    _place("Kellie's Castle", "Ipoh", "Heritage", "Batu Gajah, Perak", "Unfinished early twentieth-century mansion with distinctive colonial architecture."),
    _place("Lost World of Tambun", "Ipoh", "Theme Park", "Sunway City Ipoh, Perak", "Hot-springs resort and theme park with water rides, wildlife, and limestone scenery."),
    _place("Royal Belum State Park", "Perak", "Nature", "Gerik, Perak", "Large rainforest and lake ecosystem with guided boat and wildlife experiences."),
    _place("Taiping Lake Gardens", "Perak", "Nature", "Taiping, Perak", "Historic landscaped lake gardens with mature rain trees and walking routes."),
    _place("Taiping Zoo and Night Safari", "Perak", "Nature", "Taiping, Perak", "Zoo and night safari featuring Malaysian and international wildlife."),
    _place("Matang Mangrove Forest Reserve", "Perak", "Nature", "Matang, Perak", "Managed mangrove reserve with boardwalks and educational ecology activities."),

    # Johor
    _place("Legoland Malaysia Resort", "Johor", "Theme Park", "Medini, Iskandar Puteri, Johor", "Family resort with a Lego-themed theme park, water park, and aquarium."),
    _place("Johor Bahru Old Chinese Temple", "Johor", "Heritage", "Jalan Trus, Johor Bahru, Johor", "Historic temple in central Johor Bahru associated with the city's Chinese communities."),
    _place("Sultan Abu Bakar State Mosque", "Johor", "Heritage", "Jalan Skudai, Johor Bahru, Johor", "Victorian-Moorish mosque overlooking the Straits of Johor."),
    _place("Sultan Abu Bakar Royal Palace Museum", "Johor", "Museum", "Istana Besar, Johor Bahru, Johor", "Royal museum displaying Johor's royal history and regalia."),
    _place("Danga Bay", "Johor", "Nature", "Johor Bahru, Johor", "Waterfront leisure precinct with promenades, dining, and family activities."),
    _place("Desaru Beach", "Johor", "Nature", "Desaru, Kota Tinggi, Johor", "Long sandy beach and resort area on Johor's east coast."),
    _place("Desaru Fruit Farm", "Johor", "Nature", "Sungai Cemaran, Desaru, Johor", "Agro-tourism farm with tropical fruit tours and educational activities."),
    _place("Endau-Rompin National Park", "Johor", "Nature", "Johor-Pahang border", "Protected rainforest with waterfalls, trails, and biodiversity guided by park operators."),
    _place("Pulau Kukup National Park", "Johor", "Nature", "Kukup, Pontian, Johor", "Mangrove island national park and Ramsar wetland site."),
    _place("Tanjung Piai National Park", "Johor", "Nature", "Pontian, Johor", "Protected mangrove and coastal park at mainland continental Asia's southernmost point."),
    _place("Sultan Iskandar Marine Park", "Johor", "Nature", "Mersing, Johor", "Island and marine park area with beaches, coral reefs, and snorkelling sites."),
    _place("Rawa Island", "Johor", "Nature", "Mersing, Johor", "Small resort island with clear water, beaches, and marine activities."),

    # Pahang and Taman Negara
    _place("Taman Negara National Park", "Pahang", "Nature", "Kuala Tahan, Pahang", "Ancient rainforest destination with river crossings, jungle trails, and guided wildlife activities."),
    _place("Taman Negara Canopy Walkway", "Pahang", "Nature", "Kuala Tahan, Pahang", "Suspended canopy walkway offering elevated rainforest views; access may be weather-dependent."),
    _place("Kuala Gandah Elephant Conservation Centre", "Pahang", "Nature", "Lanchang, Pahang", "Elephant conservation and education centre operated by the Department of Wildlife and National Parks."),
    _place("Fraser's Hill", "Pahang", "Nature", "Raub, Pahang", "Cool hill resort known for birdwatching, forest trails, and colonial-era buildings."),
    _place("Bukit Tinggi Berjaya Hills", "Pahang", "Nature", "Bukit Tinggi, Bentong, Pahang", "Hill resort with a French-themed village and surrounding highland scenery."),
    _place("Janda Baik", "Pahang", "Nature", "Bentong, Pahang", "Rainforest village and retreat area with streams, homestays, and outdoor activities."),
    _place("Cherating Beach", "Pahang", "Nature", "Cherating, Kuantan, Pahang", "East-coast beach destination with resorts, surfing, and seasonal turtle conservation."),
    _place("Sungai Pandan Waterfall", "Pahang", "Nature", "Kuantan, Pahang", "Forest waterfall and picnic area near Kuantan."),

    # Kedah and Langkawi
    _place("Kota Mahsuri", "Langkawi", "Heritage", "Makam Mahsuri, Langkawi, Kedah", "Cultural complex connected with the Mahsuri legend and Langkawi folklore."),
    _place("Galeria Perdana", "Langkawi", "Museum", "Kilim, Langkawi, Kedah", "Museum displaying gifts and awards received by Malaysia's former prime minister."),
    _place("Langkawi Wildlife Park", "Langkawi", "Nature", "Jalan Ayer Hangat, Langkawi, Kedah", "Covered wildlife park with birds, mammals, reptiles, and educational exhibits."),
    _place("Laman Padi Langkawi", "Langkawi", "Museum", "Pantai Cenang, Langkawi, Kedah", "Rice museum and paddy garden explaining traditional rice cultivation."),
    _place("Telaga Tujuh Waterfalls", "Langkawi", "Nature", "Gunung Mat Cincang, Langkawi, Kedah", "Forest waterfall system with natural pools near the SkyCab area."),
    _place("Tanjung Rhu Beach", "Langkawi", "Nature", "Tanjung Rhu, Langkawi, Kedah", "Quiet northern beach with pale sand, shallow water, and views of offshore islands."),
    _place("Langkawi Craft Complex", "Langkawi", "Shopping", "Kuah, Langkawi, Kedah", "Craft centre showcasing Malaysian handicrafts, textiles, and demonstrations."),
    _place("Alor Setar Tower", "Kedah", "Heritage", "Alor Setar, Kedah", "Telecommunications tower with an observation deck overlooking Alor Setar."),

    # Sabah
    _place("Mount Kinabalu", "Sabah", "Nature", "Kinabalu Park, Ranau, Sabah", "Malaysia's highest mountain and a major climbing destination; permits and guides are required."),
    _place("Sipadan Island", "Sabah", "Nature", "Semporna, Sabah", "Protected oceanic island renowned for diving; visitor permits and operator arrangements are required."),
    _place("Mabul Island", "Sabah", "Nature", "Semporna, Sabah", "Island base for diving and snorkelling around the Semporna waters."),
    _place("Danum Valley Conservation Area", "Sabah", "Nature", "Lahad Datu, Sabah", "Pristine lowland rainforest conservation area with guided research and wildlife experiences."),
    _place("Kinabatangan Wildlife Sanctuary", "Sabah", "Nature", "Kinabatangan, Sabah", "River and forest habitat for proboscis monkeys, orangutans, birds, and pygmy elephants."),
    _place("Maliau Basin Conservation Area", "Sabah", "Nature", "Keningau, Sabah", "Remote rainforest conservation area known as Sabah's Lost World; access is controlled."),
    _place("Sabah State Museum", "Sabah", "Museum", "Kota Kinabalu, Sabah", "Museum complex covering Sabah's archaeology, ethnography, natural history, and culture."),
    _place("Signal Hill Observatory Platform", "Sabah", "Nature", "Kota Kinabalu, Sabah", "Short city viewpoint overlooking Kota Kinabalu and the islands."),
    _place("Tanjung Aru Perdana Park", "Sabah", "Nature", "Tanjung Aru, Kota Kinabalu, Sabah", "Waterfront park and popular sunset viewing area near Tanjung Aru Beach."),
    _place("Mari Mari Cultural Village", "Sabah", "Heritage", "Inanam, Kota Kinabalu, Sabah", "Living-culture attraction introducing traditional houses, crafts, food, and customs."),
    _place("Klias Wetlands", "Sabah", "Nature", "Beaufort, Sabah", "Mangrove wetland boat tours with opportunities to observe proboscis monkeys and fireflies."),
    _place("Manukan Island", "Sabah", "Nature", "Tunku Abdul Rahman Marine Park, Sabah", "Popular island for beaches, swimming, snorkelling, and short trails."),
    _place("Sapi Island", "Sabah", "Nature", "Tunku Abdul Rahman Marine Park, Sabah", "Small island with clear water, coral reefs, and beach activities."),
    _place("Poring Hot Springs", "Sabah", "Nature", "Ranau, Sabah", "Hot-spring recreation area with rainforest trails and a canopy walkway."),
    _place("Rafflesia Information Centre", "Sabah", "Nature", "Tambunan, Sabah", "Conservation and visitor centre for learning about Sabah's giant rafflesia flowers."),

    # Sarawak
    _place("Sarawak Cultural Village", "Sarawak", "Heritage", "Damai, Kuching, Sarawak", "Living museum with traditional houses, performances, and cultural demonstrations."),
    _place("Semenggoh Wildlife Centre", "Sarawak", "Nature", "Padawan, Kuching, Sarawak", "Wildlife rehabilitation centre known for its orangutan conservation programme."),
    _place("Kuching Waterfront", "Sarawak", "Heritage", "Kuching city centre, Sarawak", "Riverside promenade with historic buildings, public art, and views across the Sarawak River."),
    _place("Fort Margherita and Brooke Gallery", "Sarawak", "Museum", "Kuching, Sarawak", "Historic fort and gallery interpreting the Brooke dynasty and Sarawak's colonial history."),
    _place("Sarawak Islamic Museum", "Sarawak", "Museum", "Kuching, Sarawak", "Museum with galleries on Islamic heritage, manuscripts, architecture, and local history."),
    _place("Bako National Park", "Sarawak", "Nature", "Muara Tebas, Sarawak", "Sarawak's oldest national park, with coastal cliffs, trails, mangroves, and proboscis monkeys."),
    _place("Gunung Mulu National Park Pinnacles", "Sarawak", "Nature", "Mulu, Sarawak", "UNESCO World Heritage rainforest and limestone landscape with caves and the Pinnacles trail."),
    _place("Niah National Park", "Sarawak", "Nature", "Miri Division, Sarawak", "Archaeological and natural park centred on Niah Caves and important prehistoric remains."),
    _place("Lambir Hills National Park", "Sarawak", "Nature", "Miri, Sarawak", "Biodiverse rainforest park with waterfalls, trails, and hill viewpoints."),
    _place("Kubah National Park", "Sarawak", "Nature", "Padawan, Kuching, Sarawak", "Rainforest park known for palm diversity, waterfalls, and trails near Kuching."),
    _place("Kuching Cat Museum", "Sarawak", "Museum", "Kuching North City Hall, Sarawak", "Quirky museum dedicated to cats in art, culture, history, and popular media."),
    _place("Damai Beach", "Sarawak", "Nature", "Damai, Kuching, Sarawak", "Beach and resort area backed by Mount Santubong and coastal rainforest."),

    # Negeri Sembilan, Terengganu, Kelantan, Perlis and Putrajaya
    _place("Port Dickson Beach", "Negeri Sembilan", "Nature", "Port Dickson, Negeri Sembilan", "Popular west-coast beach district with resorts, water activities, and sunset views."),
    _place("Muzium Diraja Seri Menanti", "Negeri Sembilan", "Museum", "Seri Menanti, Negeri Sembilan", "Former royal palace museum showcasing Negeri Sembilan royal history and architecture."),
    _place("Kota Lukut Museum and Fort", "Negeri Sembilan", "Heritage", "Lukut, Negeri Sembilan", "Hilltop fort remains and museum connected with Lukut's tin-mining history."),
    _place("Redang Island", "Terengganu", "Nature", "Kuala Nerus, Terengganu", "Marine park island with clear water, coral reefs, beaches, and resort diving."),
    _place("Perhentian Islands", "Terengganu", "Nature", "Besut, Terengganu", "Twin islands known for beaches, snorkelling, diving, and marine life."),
    _place("Kenyir Lake", "Terengganu", "Nature", "Hulu Terengganu, Terengganu", "Large man-made lake surrounded by rainforest, waterfalls, and island habitats."),
    _place("Pasar Payang", "Terengganu", "Shopping", "Kuala Terengganu, Terengganu", "Central market for batik, songket, handicrafts, produce, and local food."),
    _place("Islamic Civilization Park", "Terengganu", "Heritage", "Kuala Terengganu, Terengganu", "Educational park featuring scale models of notable Islamic monuments."),
    _place("Pantai Cahaya Bulan", "Kelantan", "Nature", "Kota Bharu, Kelantan", "Historic beach and recreation area north of Kota Bharu."),
    _place("Kota Bharu State Museum", "Kelantan", "Museum", "Kota Bharu, Kelantan", "Museum presenting Kelantan's history, arts, crafts, and cultural traditions."),
    _place("Kampung Kraftangan", "Kelantan", "Shopping", "Kota Bharu, Kelantan", "Craft village with demonstrations and shops for Kelantanese batik, silver, and woodwork."),
    _place("Kuala Perlis Jetty and Waterfront", "Perlis", "Heritage", "Kuala Perlis, Perlis", "Small waterfront town and ferry gateway to Langkawi with seafood and local views."),
    _place("Gua Kelam", "Perlis", "Nature", "Kaki Bukit, Perlis", "Limestone cave and boardwalk attraction within a forest reserve."),
    _place("Putrajaya Wetlands", "Kuala Lumpur", "Nature", "Taman Wetland Putrajaya, Presint 13, 62300 Putrajaya", "Constructed wetland park with bird habitats, walking routes, and nature activities."),
    _place("Putra Mosque", "Kuala Lumpur", "Heritage", "Dataran Putra, Persiaran Perdana, Presint 1, Putrajaya", "Pink-granite mosque beside Putrajaya Lake and a major city landmark."),
    _place("Putrajaya Botanical Garden", "Kuala Lumpur", "Nature", "Taman Botani Putrajaya, Presint 1, Putrajaya", "Large themed botanical garden with Malaysian plant collections and lake views."),

    # National coverage expansion. Names and locations are checked against
    # Tourism Malaysia destination guides; changing prices remain unfilled.
    # The importer keeps these additions idempotent by place_name.
    _place_ms("Masjid Zahir", "Kedah", "Heritage", "Masjid Zahir", "Warisan & Keagamaan", "Alor Setar, Kedah", "Masjid negeri Kedah yang bersejarah dan terkenal dengan seni bina berkubah hitam."),
    _place_ms("Muzium Negeri Kedah", "Kedah", "Museum", "Muzium Negeri Kedah", "Muzium & Sejarah", "Alor Setar, Kedah", "Muzium yang memaparkan sejarah, budaya dan warisan negeri Kedah."),
    _place_ms("Balai Besar Alor Setar", "Kedah", "Heritage", "Balai Besar Alor Setar", "Warisan & Sejarah", "Alor Setar, Kedah", "Bangunan istiadat bersejarah di pusat bandar Alor Setar."),
    _place_ms("Pekan Rabu", "Kedah", "Shopping", "Pekan Rabu", "Beli-belah & Makanan", "Alor Setar, Kedah", "Kompleks membeli-belah yang menjual kraf tangan, makanan dan produk tempatan."),
    _place_ms("Lembah Bujang", "Kedah", "Heritage", "Lembah Bujang", "Warisan & Arkeologi", "Merbok, Kedah", "Tapak arkeologi tamadun awal dengan muzium dan tinggalan candi purba."),
    _place_ms("Rumah Kelahiran Tun Dr Mahathir", "Kedah", "Museum", "Rumah Kelahiran Tun Dr Mahathir", "Muzium & Sejarah", "Alor Setar, Kedah", "Rumah kelahiran yang memaparkan kehidupan awal dan sejarah Tun Dr Mahathir Mohamad."),
    _place_ms("Wat Nikrodharam", "Kedah", "Heritage", "Wat Nikrodharam", "Warisan & Keagamaan", "Alor Setar, Kedah", "Tokong Buddha Thai dengan seni bina dan hiasan yang tersendiri."),
    _place_ms("Tanjung Chali", "Kedah", "Nature", "Tanjung Chali", "Alam Semula Jadi", "Alor Setar, Kedah", "Kawasan tepi sungai untuk bersiar-siar dan menikmati suasana bandar lama."),

    _place_ms("Wang Kelian Viewpoint", "Perlis", "Nature", "Pemandangan Wang Kelian", "Alam Semula Jadi", "Wang Kelian, Perlis", "Puncak pandangan yang menghadap lembah dan landskap sempadan Malaysia-Thailand."),
    _place_ms("Taman Negeri Perlis", "Perlis", "Nature", "Taman Negeri Perlis", "Alam Semula Jadi & Kembara", "Wang Kelian, Perlis", "Kawasan hutan batu kapur untuk aktiviti alam semula jadi dan penerokaan."),
    _place_ms("Bukit Keteri", "Perlis", "Nature", "Bukit Keteri", "Alam Semula Jadi", "Chuping, Perlis", "Bukit batu kapur yang menjadi lokasi pemandangan dan aktiviti luar."),
    _place_ms("Bukit Chabang", "Perlis", "Nature", "Bukit Chabang", "Alam Semula Jadi", "Perlis", "Formasi bukit kembar yang menjadi mercu tanda landskap Perlis."),
    _place_ms("Bukit Jernih", "Perlis", "Nature", "Bukit Jernih", "Alam Semula Jadi", "Kaki Bukit, Perlis", "Kawasan rekreasi semula jadi dengan mata air dan laluan santai."),
    _place_ms("Muzium Kota Kayang", "Perlis", "Museum", "Muzium Kota Kayang", "Muzium & Sejarah", "Kuala Perlis, Perlis", "Muzium negeri yang memaparkan sejarah, arkeologi dan budaya Perlis."),
    _place_ms("Galeri Diraja Arau", "Perlis", "Heritage", "Galeri Diraja Arau", "Warisan & Diraja", "Arau, Perlis", "Galeri yang memperkenalkan sejarah dan warisan diraja Perlis."),
    _place_ms("Padang Besar", "Perlis", "Shopping", "Padang Besar", "Beli-belah", "Padang Besar, Perlis", "Kawasan sempadan yang terkenal dengan pasar, barangan tempatan dan cenderamata."),

    _place_ms("Muzium Perang Bank Kerapu", "Kelantan", "Museum", "Muzium Perang Bank Kerapu", "Muzium & Sejarah", "Kota Bharu, Kelantan", "Muzium perang yang menerangkan sejarah pendudukan Jepun di Kelantan."),
    _place_ms("Istana Jahar", "Kelantan", "Heritage", "Istana Jahar", "Warisan & Diraja", "Kota Bharu, Kelantan", "Istana kayu bersejarah yang mempamerkan warisan dan adat istiadat Kelantan."),
    _place_ms("Istana Batu", "Kelantan", "Museum", "Muzium Istana Batu", "Muzium & Diraja", "Kota Bharu, Kelantan", "Muzium bekas istana yang memaparkan koleksi keluarga diraja Kelantan."),
    _place_ms("Masjid Muhammadi", "Kelantan", "Heritage", "Masjid Muhammadi", "Warisan & Keagamaan", "Kota Bharu, Kelantan", "Masjid negeri yang bersejarah dan menjadi mercu tanda bandar Kota Bharu."),
    _place_ms("Muzium Kraftangan Kelantan", "Kelantan", "Museum", "Muzium Kraftangan Kelantan", "Kraf & Budaya", "Kota Bharu, Kelantan", "Pusat kraf yang memperkenalkan batik, songket, perak dan hasil seni tradisional."),
    _place_ms("Pantai Irama", "Kelantan", "Nature", "Pantai Irama", "Pantai & Rekreasi", "Bachok, Kelantan", "Pantai rekreasi yang popular dengan pemandangan laut dan aktiviti keluarga."),
    _place_ms("Taman Negara Gunung Stong", "Kelantan", "Nature", "Taman Negara Gunung Stong", "Alam Semula Jadi & Kembara", "Dabong, Kelantan", "Kawasan hutan dan air terjun untuk aktiviti kembara serta pemerhatian alam."),
    _place_ms("Pasar Siti Khadijah", "Kelantan", "Shopping", "Pasar Siti Khadijah", "Beli-belah & Makanan", "Kota Bharu, Kelantan", "Pasar bandar yang terkenal dengan hasil tempatan, makanan dan suasana meriah."),

    _place_ms("Muzium Negeri Sembilan", "Negeri Sembilan", "Museum", "Muzium Negeri Sembilan", "Muzium & Sejarah", "Seremban, Negeri Sembilan", "Muzium yang menerangkan sejarah, adat Perpatih dan budaya Negeri Sembilan."),
    _place_ms("Taman Tasik Seremban", "Negeri Sembilan", "Nature", "Taman Tasik Seremban", "Taman & Rekreasi", "Seremban, Negeri Sembilan", "Taman tasik bandar untuk berjalan kaki, bersantai dan aktiviti keluarga."),
    _place_ms("Muzium Tentera Darat", "Negeri Sembilan", "Museum", "Muzium Tentera Darat", "Muzium & Sejarah", "Port Dickson, Negeri Sembilan", "Muzium yang memaparkan sejarah, peralatan dan peranan Angkatan Tentera Malaysia."),
    _place_ms("Pusat Eko-Pelajaran Sungai Menyala", "Negeri Sembilan", "Nature", "Pusat Eko-Pelajaran Sungai Menyala", "Alam Semula Jadi", "Port Dickson, Negeri Sembilan", "Kawasan pendidikan alam sekitar dengan hutan paya dan aktiviti interpretasi."),
    _place_ms("Taman Negeri Kenaboi", "Negeri Sembilan", "Nature", "Taman Negeri Kenaboi", "Alam Semula Jadi & Kembara", "Jelebu, Negeri Sembilan", "Hutan perlindungan dengan sungai, gua dan laluan kembara."),
    _place_ms("Kuil Sri Balathandayuthapani", "Negeri Sembilan", "Heritage", "Kuil Sri Balathandayuthapani", "Warisan & Keagamaan", "Seremban, Negeri Sembilan", "Kuil Hindu yang menjadi sebahagian daripada warisan budaya Seremban."),
    _place_ms("Pantai Teluk Kemang", "Negeri Sembilan", "Nature", "Pantai Teluk Kemang", "Pantai & Rekreasi", "Port Dickson, Negeri Sembilan", "Pantai popular dengan kemudahan rekreasi dan aktiviti sukan air."),
    _place_ms("Alive 3D Art Gallery", "Negeri Sembilan", "Museum", "Galeri Seni 3D Alive", "Seni & Keluarga", "Port Dickson, Negeri Sembilan", "Galeri interaktif dengan mural tiga dimensi untuk aktiviti keluarga."),

    _place_ms("Masjid Sultan Salahuddin Abdul Aziz Shah", "Selangor", "Heritage", "Masjid Sultan Salahuddin Abdul Aziz Shah", "Warisan & Keagamaan", "Shah Alam, Selangor", "Masjid negeri yang terkenal dengan kubah biru dan seni bina Islam moden."),
    _place_ms("Muzium Sultan Alam Shah", "Selangor", "Museum", "Muzium Sultan Alam Shah", "Muzium & Sejarah", "Shah Alam, Selangor", "Muzium negeri yang memaparkan sejarah dan budaya Selangor."),
    _place_ms("Bukit Melawati", "Selangor", "Heritage", "Bukit Melawati", "Warisan & Sejarah", "Kuala Selangor, Selangor", "Bukit bersejarah dengan rumah api, meriam lama dan pemandangan muara."),
    _place_ms("Pusat Sains Negara Cawangan Utara", "Selangor", "Museum", "Pusat Sains Negara", "Sains & Keluarga", "Bukit Kiara, Selangor", "Pusat pameran interaktif untuk pembelajaran sains dan teknologi."),
    _place_ms("FRIM Kepong", "Selangor", "Nature", "FRIM Kepong", "Alam Semula Jadi", "Kepong, Selangor", "Kawasan hutan penyelidikan dengan laluan kanopi, denai dan aktiviti alam."),
    _place_ms("Farm In The City", "Selangor", "Nature", "Farm In The City", "Hidupan Liar & Keluarga", "Seri Kembangan, Selangor", "Taman interaksi haiwan dan pendidikan hidupan liar untuk keluarga."),
    _place_ms("Selangor Fruit Valley", "Selangor", "Nature", "Lembah Buah Selangor", "Agropelancongan", "Bestari Jaya, Selangor", "Ladang agropelancongan dengan tanaman buah dan aktiviti pendidikan."),
    _place_ms("Taman Persahabatan China-Malaysia", "Selangor", "Nature", "Taman Persahabatan China-Malaysia", "Taman & Budaya", "Kuala Lumpur-Selangor, Selangor", "Taman landskap yang menggabungkan elemen seni bina dan budaya China-Malaysia."),

    _place_ms("Istana Maziah", "Terengganu", "Heritage", "Istana Maziah", "Warisan & Diraja", "Kuala Terengganu, Terengganu", "Istana rasmi Terengganu yang menjadi mercu tanda bersejarah bandar."),
    _place_ms("Bukit Puteri", "Terengganu", "Heritage", "Bukit Puteri", "Warisan & Sejarah", "Kuala Terengganu, Terengganu", "Bukit bersejarah dengan tinggalan kubu dan pemandangan bandar."),
    _place_ms("Jeti dan Tebing Sungai Kuala Terengganu", "Terengganu", "Heritage", "Tebing Sungai Kuala Terengganu", "Warisan & Rekreasi", "Kuala Terengganu, Terengganu", "Kawasan tebing sungai untuk berjalan kaki dan menikmati suasana bandar warisan."),
    _place_ms("Batu Bersurat Terengganu", "Terengganu", "Heritage", "Batu Bersurat Terengganu", "Warisan & Sejarah", "Kuala Berang, Terengganu", "Batu bersurat penting dalam sejarah tulisan Jawi dan perkembangan Islam di Terengganu."),
    _place_ms("Taman Herba Sekayu", "Terengganu", "Nature", "Taman Herba Sekayu", "Alam Semula Jadi", "Hulu Terengganu, Terengganu", "Taman pendidikan yang memperkenalkan tumbuhan herba tempatan."),
    _place_ms("Santuari Kelah", "Terengganu", "Nature", "Santuari Kelah", "Alam Semula Jadi", "Kuala Berang, Terengganu", "Kawasan sungai untuk melihat ikan kelah dalam habitat semula jadi."),
    _place_ms("Pelayaran Sungai Marang", "Terengganu", "Nature", "Pelayaran Sungai Marang", "Alam Semula Jadi", "Marang, Terengganu", "Lawatan bot menyusuri sungai, kampung dan landskap pesisir Marang."),
    _place_ms("Pulau Kapas", "Terengganu", "Nature", "Pulau Kapas", "Pulau & Pantai", "Marang, Terengganu", "Pulau tropika dengan pantai, air jernih, snorkeling dan suasana santai."),

    _place_ms("Taman Negara Johor Endau-Rompin Peta", "Johor", "Nature", "Taman Negara Johor Endau-Rompin Peta", "Alam Semula Jadi & Kembara", "Kahang, Johor", "Pintu masuk hutan hujan dan kawasan air terjun untuk aktiviti kembara berpandu."),
    _place_ms("Zoo Johor", "Johor", "Nature", "Zoo Johor", "Hidupan Liar & Keluarga", "Johor Bahru, Johor", "Zoo bandar dengan koleksi haiwan dan aktiviti pendidikan keluarga."),
    _place_ms("Air Terjun Kota Tinggi", "Johor", "Nature", "Air Terjun Kota Tinggi", "Alam Semula Jadi", "Kota Tinggi, Johor", "Air terjun rekreasi dengan kolam dan kawasan berkelah."),
    _place_ms("Muzium Nelayan Tanjung Balau", "Johor", "Museum", "Muzium Nelayan Tanjung Balau", "Muzium & Budaya", "Tanjung Balau, Johor", "Muzium yang memperkenalkan kehidupan nelayan, peralatan dan tradisi pesisir."),
    _place_ms("Desaru Coast Adventure Waterpark", "Johor", "Theme Park", "Taman Air Desaru Coast", "Taman Tema & Keluarga", "Desaru, Johor", "Taman air keluarga dengan gelongsor dan aktiviti rekreasi."),
    _place_ms("Muzium Tokoh Johor", "Johor", "Museum", "Muzium Tokoh Johor", "Muzium & Sejarah", "Johor Bahru, Johor", "Muzium yang memperkenalkan tokoh dan sumbangan penting negeri Johor."),
    _place_ms("Taman Negara Johor Tanjung Piai", "Johor", "Nature", "Taman Negara Johor Tanjung Piai", "Alam Semula Jadi", "Pontian, Johor", "Taman paya bakau dengan laluan papan dan mercu tanda hujung selatan tanah besar Asia."),
    _place_ms("Pulau Besar Mersing", "Johor", "Nature", "Pulau Besar Mersing", "Pulau & Pantai", "Mersing, Johor", "Pulau pesisir dengan pantai, terumbu karang dan aktiviti laut."),

    # Ipoh is a separate destination key in the application, so keep its
    # city attractions under Ipoh even when official sources group them under Perak.
    _place_ms("Stesen Kereta Api Ipoh", "Ipoh", "Heritage", "Stesen Kereta Api Ipoh", "Warisan & Seni Bina", "Jalan Panglima Bukit Gantang Wahab, Ipoh, Perak", "Bangunan stesen ikonik yang dikenali sebagai hotel zaman kolonial dan pintu masuk bandar lama Ipoh."),
    _place_ms("Menara Jam Memorial Birch Ipoh", "Ipoh", "Heritage", "Menara Jam Memorial Birch Ipoh", "Warisan & Sejarah", "Dataran Ipoh, Ipoh, Perak", "Menara jam bersejarah di pusat bandar Ipoh yang dikelilingi bangunan warisan."),
    _place_ms("Muzium Geologi Ipoh", "Ipoh", "Museum", "Muzium Geologi Ipoh", "Muzium & Sains", "Jalan Sultan Azlan Shah, Ipoh, Perak", "Muzium yang mempamerkan mineral, fosil dan sejarah geologi Perak."),
    _place_ms("Muzium Darul Ridzuan Ipoh", "Ipoh", "Museum", "Muzium Darul Ridzuan Ipoh", "Muzium & Sejarah", "Jalan Panglima Bukit Gantang Wahab, Ipoh, Perak", "Muzium yang memperkenalkan sejarah pentadbiran dan pembangunan bandar Ipoh serta negeri Perak."),
    _place_ms("Taman Rekreasi Gunung Lang Ipoh", "Ipoh", "Nature", "Taman Rekreasi Gunung Lang Ipoh", "Alam Semula Jadi", "Jalan Kuala Kangsar, Ipoh, Perak", "Taman tasik dengan bukit batu kapur, denai, bot dan pemandangan semula jadi."),
    _place_ms("Masjid Negeri Perak", "Ipoh", "Heritage", "Masjid Negeri Perak", "Warisan & Keagamaan", "Jalan Sultan Idris Shah, Ipoh, Perak", "Masjid negeri yang menjadi mercu tanda seni bina dan keagamaan Ipoh."),
    _place_ms("Taman Tema Animasi MAPS Ipoh", "Ipoh", "Theme Park", "Taman Tema Animasi MAPS Ipoh", "Taman Tema & Keluarga", "Meru Raya, Ipoh, Perak", "Bekas tapak taman tema animasi; semak status operasi semasa sebelum merancang lawatan."),
    _place_ms("Laluan Sungai Kinta Ipoh", "Ipoh", "Nature", "Laluan Sungai Kinta Ipoh", "Taman & Rekreasi", "Pusat bandar Ipoh, Perak", "Laluan tepi sungai untuk berjalan kaki dan menikmati pemandangan bandar Ipoh."),

    _place_ms("Teluk Cempedak", "Pahang", "Nature", "Teluk Cempedak", "Pantai & Rekreasi", "Kuantan, Pahang", "Pantai bandar yang popular untuk berjalan kaki, menikmati matahari terbenam dan rekreasi."),
    _place_ms("Masjid Negeri Pahang", "Pahang", "Heritage", "Masjid Negeri Pahang", "Warisan & Keagamaan", "Kuantan, Pahang", "Masjid negeri yang menjadi mercu tanda seni bina dan keagamaan Kuantan."),
    _place_ms("Muzium Sultan Abu Bakar", "Pahang", "Museum", "Muzium Sultan Abu Bakar", "Muzium & Sejarah", "Pekan, Pahang", "Muzium negeri yang memaparkan sejarah dan warisan diraja Pahang."),
    _place_ms("Pusat Pemuliharaan Penyu Cherating", "Pahang", "Nature", "Pusat Pemuliharaan Penyu Cherating", "Alam Semula Jadi", "Cherating, Pahang", "Pusat pendidikan dan pemuliharaan penyu di pesisir timur Pahang."),
    _place_ms("Air Terjun Sungai Pandan", "Pahang", "Nature", "Air Terjun Sungai Pandan", "Alam Semula Jadi", "Kuantan, Pahang", "Air terjun hutan dengan kolam dan kawasan berkelah."),
    _place_ms("Pantai Balok", "Pahang", "Nature", "Pantai Balok", "Pantai & Rekreasi", "Kuantan, Pahang", "Pantai pesisir timur untuk rekreasi santai dan pemandangan laut."),
    _place_ms("Muzium Sultan Abu Bakar Pekan", "Pahang", "Museum", "Muzium Sultan Abu Bakar Pekan", "Muzium & Sejarah", "Pekan, Pahang", "Koleksi sejarah dan kebudayaan negeri Pahang di bandar diraja Pekan."),
    _place_ms("Taman Esplanad Kuantan", "Pahang", "Nature", "Taman Esplanad Kuantan", "Taman & Rekreasi", "Kuantan, Pahang", "Ruang tepi sungai untuk berjalan kaki dan menikmati pemandangan bandar."),

    _place_ms("Birch Memorial Clock Tower", "Perak", "Heritage", "Menara Jam Memorial Birch", "Warisan & Sejarah", "Ipoh, Perak", "Menara jam bersejarah di pusat bandar Ipoh dengan panel tokoh dan tamadun dunia."),
    _place_ms("Muzium Darul Ridzuan", "Perak", "Museum", "Muzium Darul Ridzuan", "Muzium & Sejarah", "Ipoh, Perak", "Muzium negeri yang menerangkan sejarah pentadbiran dan pembangunan Perak."),
    _place_ms("Muzium Geologi Ipoh", "Perak", "Museum", "Muzium Geologi Ipoh", "Muzium & Sains", "Ipoh, Perak", "Muzium yang mempamerkan mineral, fosil dan geologi unik Perak."),
    _place_ms("Taman Rekreasi Gunung Lang", "Perak", "Nature", "Taman Rekreasi Gunung Lang", "Alam Semula Jadi", "Ipoh, Perak", "Taman tasik dan batu kapur dengan denai, bot serta pemandangan semula jadi."),
    _place_ms("Kinta Riverwalk", "Perak", "Nature", "Kinta Riverwalk", "Taman & Rekreasi", "Ipoh, Perak", "Laluan tepi sungai untuk berjalan kaki dan menikmati suasana malam Ipoh."),
    _place_ms("Galeri Sultan Azlan Shah", "Perak", "Museum", "Galeri Sultan Azlan Shah", "Muzium & Diraja", "Kuala Kangsar, Perak", "Galeri diraja yang memaparkan sejarah, koleksi dan kehidupan Sultan Perak."),
    _place_ms("Masjid Ubudiah", "Perak", "Heritage", "Masjid Ubudiah", "Warisan & Keagamaan", "Kuala Kangsar, Perak", "Masjid diraja yang terkenal dengan kubah dan seni bina Islam yang indah."),
    _place_ms("Kompleks Sejarah Pasir Salak", "Perak", "Heritage", "Kompleks Sejarah Pasir Salak", "Warisan & Sejarah", "Pasir Salak, Perak", "Kompleks sejarah yang menerangkan perjuangan dan tokoh tempatan Perak."),
    _place_ms("Jambatan Victoria", "Perak", "Heritage", "Jambatan Victoria", "Warisan & Kejuruteraan", "Kuala Kangsar, Perak", "Jambatan kereta api bersejarah yang merentasi Sungai Perak."),

    _place_ms("Taman Saujana Hijau", "Kuala Lumpur", "Nature", "Taman Saujana Hijau", "Taman & Rekreasi", "Taman Saujana Hijau, Precinct 11, Putrajaya", "Taman bukit bertema dengan laluan berjalan kaki dan pemandangan Putrajaya.", "Taman Saujana Hijau, Presint 11, Putrajaya"),
    _place_ms("Jambatan Seri Wawasan", "Kuala Lumpur", "Heritage", "Jambatan Seri Wawasan", "Mercu Tanda", "Jambatan Seri Wawasan, between Precinct 2 and Precinct 8, Putrajaya", "Jambatan ikonik berbentuk layar dengan pemandangan tasik dan bandar.", "Jambatan Seri Wawasan, antara Presint 2 dan Presint 8, Putrajaya"),
    _place_ms("Perdana Putra", "Kuala Lumpur", "Heritage", "Perdana Putra", "Mercu Tanda & Pentadbiran", "Perdana Putra, Persiaran Perdana, Precinct 1, Putrajaya", "Kompleks pejabat kerajaan di atas bukit yang menjadi mercu tanda Putrajaya.", "Perdana Putra, Persiaran Perdana, Presint 1, Putrajaya"),
    _place_ms("Tasik Putrajaya", "Kuala Lumpur", "Nature", "Tasik Putrajaya", "Alam Semula Jadi & Rekreasi", "Putrajaya Lake (access via Dataran Putra), Precinct 1, Putrajaya", "Tasik bandar untuk aktiviti bot, pemandangan jambatan dan rekreasi tepi air.", "Tasik Putrajaya (akses Dataran Putra), Presint 1, Putrajaya"),
    _place_ms("Astaka Maghribi", "Kuala Lumpur", "Heritage", "Astaka Maghribi", "Warisan & Seni Bina", "Astaka Morocco, Taman Botani Putrajaya, Precinct 1, Putrajaya", "Bangunan hiasan yang menampilkan seni bina Maghribi dan taman landskap.", "Astaka Morocco, Taman Botani Putrajaya, Presint 1, Putrajaya"),
    _place_ms("Marina Putrajaya", "Kuala Lumpur", "Nature", "Marina Putrajaya", "Rekreasi Air", "Marina Putrajaya, Precinct 5, Putrajaya", "Kawasan tepi tasik dengan aktiviti air dan pemandangan bandar.", "Marina Putrajaya, Presint 5, Putrajaya"),
    _place_ms("Taman Ekuin Putrajaya", "Kuala Lumpur", "Nature", "Taman Ekuin Putrajaya", "Taman & Rekreasi", "Taman Ekuestrian Putrajaya, Precinct 5, Putrajaya", "Taman rekreasi dengan ruang hijau, laluan santai dan aktiviti keluarga.", "Taman Ekuestrian Putrajaya, Presint 5, Putrajaya"),

    _place_ms("Ripley's Believe It or Not! Genting", "Genting Highlands", "Museum", "Ripley's Believe It or Not! Genting", "Muzium & Hiburan", "SkyAvenue, Genting Highlands, Pahang", "Tarikan interaktif yang mempamerkan koleksi pelik, unik dan menghiburkan."),
    _place_ms("Genting Strawberry Leisure Farm", "Genting Highlands", "Nature", "Ladang Strawberi Genting", "Agropelancongan", "Gohtong Jaya, Genting Highlands, Pahang", "Ladang tanah tinggi dengan strawberi, bunga dan aktiviti keluarga."),
    _place_ms("Happy Bee Farm", "Genting Highlands", "Nature", "Ladang Lebah Happy Bee", "Agropelancongan", "Gohtong Jaya, Genting Highlands, Pahang", "Ladang pendidikan tentang lebah, madu, bunga dan hasil pertanian."),
    _place_ms("Genting Bowl", "Genting Highlands", "Theme Park", "Genting Bowl", "Hiburan Keluarga", "First World Plaza, Genting Highlands, Pahang", "Pusat boling dalaman untuk aktiviti santai bersama keluarga dan rakan."),
    _place_ms("Muzium Seni Digital Genting", "Genting Highlands", "Museum", "Muzium Seni Digital Genting", "Seni & Hiburan", "Genting Highlands, Pahang", "Ruang seni digital interaktif dengan pengalaman visual untuk pengunjung."),
    _place_ms("Taman Rekreasi Gohtong Jaya", "Genting Highlands", "Nature", "Taman Rekreasi Gohtong Jaya", "Alam Semula Jadi", "Gohtong Jaya, Genting Highlands, Pahang", "Kawasan rekreasi tanah tinggi dengan udara nyaman dan pemandangan bukit."),
]
