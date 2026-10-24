# Kuala Lumpur / Putrajaya attraction merge

Moved the 10 Putrajaya attraction records into the Kuala Lumpur attraction destination. Their user-facing addresses still identify the Putrajaya precinct/access location. Food records were left untouched.

Address locations were checked against Perbadanan Putrajaya / official Putrajaya tourism sources:
- Wetland Park is in Presint 13: https://gerbang.ppj.gov.my/second-page/latar-belakang-taman-6
- Putrajaya map and guide identifies the Botanical Garden, Putra Mosque and bridges: https://www.ppj.gov.my/storage/13257/Putrajaya-Map-and-Guide-compressed.pdf
- Saujana Hijau, Presint 11: https://www.ppj.gov.my/second-page/latar-belakang-taman
- Seri Wawasan bridge links Presint 2 and Presint 8: https://ezkiosk.ppj.gov.my/place/2646/
- Perdana Putra: https://tourism.ppj.gov.my/destination/detail/55
- Astaka Morocco Pavilion: https://tourism.ppj.gov.my/destination/detail/56
- Marina Putrajaya is at the lakeside of Presint 5: https://tourism.ppj.gov.my/destination/detail/5
- Equestrian Park is in Presint 5: https://www.ppj.gov.my/second-menu/taman-ekuestrian-putrajaya

The Tasik Putrajaya address names Dataran Putra as an access anchor, not as the lake’s full extent. Refer to the JSON for row-level before/after values and source URLs.

Database backup: `database/travel.db.backup-merge-putrajaya-attractions-20261024`
Post-update attraction counts: Kuala Lumpur 33; Putrajaya 0.
Food counts unchanged: Kuala Lumpur 15; Putrajaya 15.
Integrity check: ok.
