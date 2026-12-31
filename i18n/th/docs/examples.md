# ตัวอย่างการใช้งานจริง

[English](../../../docs/examples.md) · [简体中文](../../zh-CN/docs/examples.md) · [日本語](../../ja/docs/examples.md) · [Español](../../es/docs/examples.md) · [Português](../../pt-BR/docs/examples.md) · [Tiếng Việt](../../vi/docs/examples.md) · [Türkçe](../../tr/docs/examples.md) · [Deutsch](../../de/docs/examples.md) · [हिन्दी](../../hi/docs/examples.md) · [한국어](../../ko/docs/examples.md) · [العربية](../../ar/docs/examples.md) · [Русский](../../ru/docs/examples.md) · [Bahasa Indonesia](../../id/docs/examples.md) · [Italiano](../../it/docs/examples.md) · [Svenska](../../sv/docs/examples.md) · [Polski](../../pl/docs/examples.md) · [Shqip](../../sq/docs/examples.md) · [繁體中文](../../zh-TW/docs/examples.md) · [मराठी](../../mr/docs/examples.md) · ไทย

ผลการทดสอบจริงบนแอป Open Source โดยไม่ได้จงใจใส่บั๊กเพิ่ม ตัวเลขทั้งหมดมาจาก [ผลการทดสอบ](../../../docs/runs/) ซึ่งแสดงรายงานแยกตามอุปกรณ์แต่ละเครื่อง

## ไม่ได้มีแค่การช่วยการเข้าถึง

ตัวอักษรขนาดใหญ่ทำให้เห็นปัญหาบนภาพหน้าจอได้ชัดที่สุด แต่นั่นเป็นเพียงส่วนเล็ก ๆ ของสิ่งที่ Agent รายงาน Persona แต่ละแบบมีเป้าหมาย (เช่น "ทำงานหนึ่งอย่างให้เสร็จโดยไม่ใช้ภาษาอังกฤษ", "กรอกอักขระภาษาตุรกี อีโมจิ และข้อความยาวมากลงในช่องข้อความทุกช่อง", "ออกจากแอประหว่างทำงานแล้วกลับเข้ามาใหม่") และพยายามบรรลุเป้าหมายเหมือนผู้ใช้ใหม่ Agent จึงรายงานทุกอุปสรรคที่พบ:

- **ขั้นตอนใช้งานที่ผิดพลาดและความล้มเหลวที่ไม่มีการแจ้งเตือน**: รายการอุปกรณ์โหลดไม่สิ้นสุดโดยไม่บอกว่าไม่พบอุปกรณ์ (12 จาก 20 เครื่อง), การส่งที่ล้มเหลวแต่แจ้งเพียง "Error", กล่องโต้ตอบที่รอไม่สิ้นสุดเมื่อปลายทางไม่ตอบสนอง, กล่องข้อความที่ทิ้งสิ่งที่พิมพ์ไว้เพราะเผลอแตะเพียงครั้งเดียว
- **การเริ่มใช้งานและสิทธิ์**: AnkiDroid ไม่ยอมให้ตั้งค่าต่อจนกว่าจะอนุญาตให้เข้าถึงไฟล์ทั้งหมดบนหน้าการตั้งค่าระบบ โดยไม่อธิบายเหตุผล (8 จาก 10 Agent)
- **คำแปล**: "Get started" ยังเป็นภาษาอังกฤษบนโทรศัพท์ภาษาโปรตุเกส สเปน และญี่ปุ่น, แท็บ # ใช้ชื่อ "Jogo da velha" (เกมโอเอกซ์) ในภาษาโปรตุเกส, ขนาดเขียนเป็น "B 14" ในภาษาอาหรับ, วันที่แสดงรูปแบบ ISO แทนรูปแบบของโทรศัพท์, นโยบายความเป็นส่วนตัวมีเฉพาะภาษาอังกฤษ
- **ข้อความใน UI**: คำสะกดผิดในตัวอย่างทางการของ Flutter, ข้อความถูกนับเป็น "Files: 1", ข้อความ "#16 #15" บนหน้าหลักโดยไม่มีคำอธิบาย
- **อุปกรณ์**: แท็บเล็ตแสดง Layout ของโทรศัพท์เป็นคอลัมน์แคบ ๆ, แป้นพิมพ์บังปุ่ม Cancel และ Confirm, แถบนำทาง Android บังรายการท้ายสุด, แอปไม่ใช้การตั้งค่า Dark Mode
- **ข้อมูล**: ข้อมูลไม่ถูกเก็บไว้เมื่อเปิดแอปใหม่ (ในแอปตัวอย่าง)

บน LocalSend บั๊ก 34 จาก 46 รายการไม่เกี่ยวกับขนาดตัวอักษรหรือ Accessibility แต่ละรายงานยังลงท้ายด้วยความคิดเห็นของ Persona และคะแนนเต็ม 10 (จะเก็บแอปนี้ไว้ใช้หรือไม่?) ผลการทดสอบจึงแสดงจุดที่ผู้ใช้ใหม่สับสน ไม่ใช่แค่สิ่งที่ทำงานผิดพลาด

<a id="localsend-20-agents-20-devices-14-languages"></a>

## LocalSend: 20 Agent, 20 อุปกรณ์, 14 ภาษา

<p align="center"><img src="../../../assets/real-findings-localsend-20.png" alt="หน้าจอ LocalSend สี่ภาพที่มีแถบเตือน Overflow ของ Flutter แต่ละปัญหาถูกตีกรอบสีแดง: Pixel 7 ที่ตัวอักษร 200% ซึ่งปุ่ม Send ทั้งหกปุ่มล้นพื้นที่, iPhone SE ภาษาสวีเดนที่ขนาดตัวอักษรใหญ่ที่สุดซึ่งกล่องข้อความล้น 149 พิกเซลและซ่อนช่องข้อความกับปุ่ม Confirm, iPad Air ภาษาเยอรมันที่ปุ่ม Add ล้นการ์ด 114 พิกเซล และ iPhone SE ภาษาฝรั่งเศสที่ขนาดตัวอักษรเริ่มต้นซึ่งแถวหนึ่งล้น 28 พิกเซล" width="100%"></p>

[LocalSend](https://github.com/localsend/localsend) เป็นแอป Flutter ที่มี 100k ดาว สิ่งที่ Agent พบ:

- iPhone SE ภาษาสวีเดน ขนาดตัวอักษรใหญ่ที่สุดของ iOS: กล่องข้อความล้น 149 px ทำให้ช่องข้อความและปุ่ม Confirm อยู่นอกหน้าจอ จึงส่งข้อความไม่ได้เลย
- Pixel 7 ที่ขนาดตัวอักษร 200% ของ Android: ปุ่ม Send ทั้งหกปุ่มล้นพื้นที่จนข้อความบนปุ่มถูกตัดครึ่ง พบปัญหาเดียวกันบน iPhone 16 Plus ภาษาอิตาลีที่ขนาด Accessibility ระดับแรก
- iPad Air ภาษาเยอรมันที่ขนาดตัวอักษรใหญ่: "Hinzufügen" ล้นการ์ด 114 px และค่าต่าง ๆ ใน Settings ถูกตัดกลางคำ
- iPhone SE ภาษาฝรั่งเศสที่ขนาดตัวอักษรเริ่มต้น: "Recevoir via un lien" ล้น 28 px และบังช่องทำเครื่องหมาย
- Pixel Tablet ภาษาสเปน: แป้นพิมพ์บังปุ่ม Cancel และ Confirm ในกล่องที่อยู่
- การส่งด้วยตนเองที่ล้มเหลวแจ้งเพียง "Error", "Erreur", "Fehler", "エラー", "Hata" หรือ "Erro" โดยไม่บอกสาเหตุ บน iOS ที่อยู่ที่ไม่ตอบสนองทำให้กล่องโต้ตอบค้างรอโดยไม่แสดงความคืบหน้า (สาม Agent)

รายงานรวม 103 รายการ (1 ปัญหาที่ทำให้ใช้งานต่อไม่ได้, 15 ปัญหาร้ายแรง) หลังจัดกลุ่มด้วยคน พบเป็นบั๊กไม่ซ้ำกัน 46 รายการ และส่วนใหญ่พบจากโทรศัพท์เพียงเครื่องเดียว:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/bugs-per-phone-dark.svg">
  <img src="../../../assets/bugs-per-phone-light.svg" alt="บั๊ก LocalSend 29 จาก 46 รายการพบจากโทรศัพท์เพียงเครื่องเดียว รวมถึงปัญหาเดียวที่ทำให้ใช้งานต่อไม่ได้ 6 รายการพบจาก 2 เครื่อง 6 รายการพบจาก 3 เครื่อง และอย่างละหนึ่งรายการพบจาก 4, 5, 6, 10 และ 12 เครื่อง ได้แก่ ปุ่ม Send ล้นเมื่อใช้ตัวอักษรใหญ่, ปุ่มไอคอนที่ไม่มีป้าย Accessibility, การส่งล้มเหลวที่แจ้งเพียง Error, ค่า Settings ถูกตัดกลางคำ และรายการอุปกรณ์ที่โหลดไม่สิ้นสุด ไม่มีบั๊กใดพบมากกว่า 12 จาก 20 เครื่อง" width="100%">
</picture>

69 นาทีตั้งแต่เริ่มจนถึงรายงานสุดท้าย (แพ็กเกจ Free รัน macOS ได้พร้อมกัน 5 Job) ค่าใช้จ่ายในการใช้โมเดลรวม $4.62 สำหรับทั้ง 20 ตัว รายงานทั้งหมดแยกตามอุปกรณ์: [docs/runs/localsend-20.md](../../../docs/runs/localsend-20.md) ทดลองรันเอง:

```bash
gh workflow run agent-testers.yml -f source_repo=localsend/localsend -f app_dir=app \
  -f app_id=org.localsend.localsend_app -f android_personas=all -f ios_personas=all -f record_video=true
```

<a id="ankidroid-10-agents-straight-from-the-release-apk"></a>

## AnkiDroid: 10 Agent จาก Release APK โดยตรง

<p align="center"><img src="../../../assets/real-findings-ankidroid.png" alt="หน้าจอ AnkiDroid สี่ภาพ แต่ละปัญหาถูกตีกรอบสีแดง: Pixel 7 ที่ตัวอักษร 200% ซึ่งปุ่ม Again, Hard, Good และ Easy ถูกตัดครึ่ง (แสดงภาพขยาย), หน้า Statistics ของโทรศัพท์เครื่องเดียวกันซึ่งข้อความล้นขอบด้านขวา และหน้าต้อนรับภาษาโปรตุเกสกับญี่ปุ่นที่ปุ่ม Get started ยังเป็นภาษาอังกฤษ" width="100%"></p>

[AnkiDroid](https://github.com/ankidroid/Anki-Android) เป็นแอป Kotlin ที่มี 12k ดาว ทดสอบด้วย Agent 10 ตัวบน Android Emulator 10 เครื่อง โดยใช้ APK จาก GitHub Release ของแอปโดยตรง ไม่ต้อง Build:

- Pixel 7 ที่ขนาดตัวอักษร 200% ของ Android: ปุ่ม Again / Hard / Good / Easy ถูกตัดครึ่ง และข้อความ Statistics ล้นขอบขวา Agent อีกตัวพบว่าปุ่มยังถูกตัดบน 2.26 alpha ทั้งสองแถวเมื่อเปิด "Show large answer buttons"
- หน้าต้อนรับแสดง "Get started" เป็นภาษาอังกฤษบนอุปกรณ์ที่ตั้งภาษาโปรตุเกส สเปน และญี่ปุ่น แม้ข้อความอื่นบนหน้าจอจะแปลแล้ว (Agent สามตัวพบแยกกัน)

83 รายงาน จัดกลุ่มเป็นปัญหาไม่ซ้ำกัน 43 รายการ (สองรายการเกิดจาก System WebView ที่ล้าสมัยในอิมเมจ Emulator ของ Android 10 และ 11 ไม่ใช่จากแอป) ใช้เวลาต่ำกว่า 10 นาทีตั้งแต่เริ่มจนถึงรายงานสุดท้าย ค่าใช้จ่ายในการใช้โมเดล $4.69 สำหรับทั้ง 10 ตัว รายงานทั้งหมด: [docs/runs/ankidroid-10.md](../../../docs/runs/ankidroid-10.md) ทดลองรันเอง:

```bash
gh workflow run agent-testers.yml -f app_dir=. -f app_id=com.ichi2.anki -f brief=briefs/ankidroid.md \
  -f android_build="curl -fsSL -o anki.apk https://github.com/ankidroid/Anki-Android/releases/download/v2.25.3/AnkiDroid-2.25.3-full-universal.apk" \
  -f apk_path=anki.apk -f android_personas=all -f ios_personas=none -f block_hosts="ankiweb.net www.google-analytics.com"
```

<a id="flutters-official-animations-sample"></a>

## แอปตัวอย่าง animations ทางการของ Flutter

<p align="center"><img src="../../../assets/real-finding-flutter.png" alt="โทรศัพท์สองเครื่องแสดงหน้าจอเดียวกันของแอปตัวอย่าง animations ของ Flutter ได้แก่ Pixel 7 และ iPhone SE ภาษาฝรั่งเศส โดยวงกลมข้อความ Streamling your courses: Agent ทั้งสองรายงานคำสะกดผิดนี้ด้วยตัวเอง" width="100%"></p>

ใน [แอปตัวอย่างของ flutter/packages](https://github.com/flutter/packages/tree/main/packages/animations/example) Agent บน Pixel 7 และอีกตัวบน iPhone SE ภาษาฝรั่งเศส ต่างรายงานคำสะกดผิดเดียวกันคือ "Streamling your courses" ([บรรทัด 110](https://github.com/flutter/packages/blob/main/packages/animations/example/lib/shared_axis_transition.dart#L110)) และ Agent บน Android สังเกตว่าแอปไม่ใช้การตั้งค่า Dark Mode ใช้เวลา 19 นาที ค่าใช้จ่ายในการใช้โมเดล $0.47

ลองรันกับแอปของคุณแล้วหรือยัง? [แบ่งปันสิ่งที่พบ](https://github.com/pierridotite/mobile-agent-testers/issues/new?title=Finding:%20) เพื่อเพิ่มใน [ผลการทดสอบ](../../../docs/runs/) หากคุณดูแลแอปใดแอปหนึ่งในนี้และคิดว่ารายงานผิดพลาด ให้เปิด Issue เพื่อแก้ไขและทดสอบใหม่
