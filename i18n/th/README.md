<div align="center">

<img src="../../assets/logo.svg" alt="" width="96" height="96">

# mobile-agent-testers

**ผู้ทดสอบ AI 20 ตัว บนโทรศัพท์ 20 เครื่องพร้อมกัน ด้วย Runner ฟรีของ GitHub**

[![Tests](https://github.com/pierridotite/mobile-agent-testers/actions/workflows/tests.yml/badge.svg)](https://github.com/pierridotite/mobile-agent-testers/actions/workflows/tests.yml)
[![Stars](https://img.shields.io/github/stars/pierridotite/mobile-agent-testers?style=flat)](https://github.com/pierridotite/mobile-agent-testers/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](../../LICENSE)
![iOS + Android](https://img.shields.io/badge/platforms-iOS%20%2B%20Android-blue)
![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-orange)
[![Paper](https://img.shields.io/badge/paper-Explore--Compile--Replay-18181B)](https://doi.org/10.5281/zenodo.24565285)

**[ตัวอย่าง](docs/examples.md)** · **[แดชบอร์ดตัวอย่าง](https://pierridotite.github.io/mobile-agent-testers/)** · **[เปรียบเทียบ](../../docs/compare.md)** · **[FAQ](docs/faq.md)** · **[บทบาทจำลอง (Personas)](../../personas.json)** · **[ร่วมพัฒนา](../../CONTRIBUTING.md)**

<sub>[English](../../README.md) · [简体中文](../zh-CN/README.md) · [日本語](../ja/README.md) · [Español](../es/README.md) · [Português](../pt-BR/README.md) · [Tiếng Việt](../vi/README.md) · [Türkçe](../tr/README.md) · [Deutsch](../de/README.md) · [हिन्दी](../hi/README.md) · [한국어](../ko/README.md) · [العربية](../ar/README.md) · [Русский](../ru/README.md) · [Bahasa Indonesia](../id/README.md) · [Italiano](../it/README.md) · [Svenska](../sv/README.md) · [Polski](../pl/README.md) · [Shqip](../sq/README.md) · [繁體中文](../zh-TW/README.md) · [मराठी](../mr/README.md) · ไทย</sub>

<sub>ส่วนหนึ่งของชุด Agent สำหรับทดสอบที่สร้างบน ECR: **mobile-agent-testers** · [web-agent-testers](https://github.com/pierridotite/web-agent-testers) · [Explore-Compile-Replay](https://github.com/pierridotite/explore-compile-replay) · [หน้าหลัก](https://pierridotite.github.io/explore-compile-replay/)</sub>

<a href="https://www.linkedin.com/in/pierre-raffalli/"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/linkedin-follow-dark.svg"><img src="../../assets/linkedin-follow-light.svg" alt="ติดตาม Pierre Raffalli บน LinkedIn" width="250" height="40"></picture></a>
<a href="https://doi.org/10.5281/zenodo.24565285"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/paper-button-dark.svg"><img src="../../assets/paper-button-light.svg" alt="อ่านบทความวิจัย ECR บน Zenodo" width="250" height="40"></picture></a><br>
<a href="https://trendshift.io/repositories/371956?utm_source=trendshift-badge&amp;utm_medium=badge&amp;utm_campaign=badge-trendshift-371956" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/trendshift/repositories/371956/daily?language=Python" alt="pierridotite%2Fmobile-agent-testers | Trendshift" width="250" height="55"/></a>
<a href="https://trendshift.io/repositories/371956?utm_source=trendshift-badge&amp;utm_medium=badge&amp;utm_campaign=badge-trendshift-371956" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/trendshift/repositories/371956/daily" alt="pierridotite%2Fmobile-agent-testers | Trendshift" width="250" height="55"/></a>

<sub>ฉบับแปลจาก README ภาษาอังกฤษ อาจอัปเดตช้ากว่าต้นฉบับ โปรดอ้างอิง [README.md](../../README.md) เป็นหลัก</sub>

</div>

<p align="center"><a href="../../assets/launch-video.mp4"><img src="../../assets/launch-video.gif" alt="วิดีโอเปิดตัว 26 วินาที เริ่มจากภาพบันทึกหน้าจอจริงของ AI ทดสอบ 20 ตัวที่ใช้ LocalSend พร้อมกัน บน Android Emulator 10 เครื่อง และ iOS Simulator 10 เครื่อง รวม 14 ภาษา แต่ละเครื่องแสดงจำนวนปัญหาที่รายงาน รวมทั้งหมด 103 รายการ จากนั้นเป็นแผนผังของแอปตัวอย่างบนแดชบอร์ด แสดงทุกหน้าจอ เส้นทางสีแยกตามผู้ทดสอบ บั๊กที่ถูกแปลงเป็นชุดทดสอบ และการเล่นซ้ำเส้นทางโดยไม่ใช้โมเดล คลิกเพื่อเปิดวิดีโอพร้อมเสียง" width="100%"></a><br>

**สรุปสั้น ๆ:** ผู้ทดสอบแต่ละตัวคือ Claude Code Agent ที่มี Android Emulator หรือ iOS Simulator ของตัวเองบน GitHub Actions โดยสวมบทบาทผู้ใช้จำลอง (Persona) เช่น iPhone SE ภาษาสวีเดน ที่ขนาดตัวอักษรใหญ่ที่สุด, Pixel 7 ที่ 200%, iPad ภาษาเยอรมัน หรือการแสดงภาษาอาหรับจากขวาไปซ้าย ใช้แอปของคุณเหมือนผู้ใช้ใหม่ หรือทดสอบฟีเจอร์ที่คุณระบุ แล้วเขียนรายงานบั๊กพร้อมภาพหน้าจอ เพื่อค้นหาปัญหาที่ไม่มีใครนึกถึง รองรับ Flutter, React Native, Expo, Kotlin และ Swift แบบ Native, Kotlin Multiplatform, Capacitor และ .NET MAUI

**ข้อจำกัด:** ไม่ใช่สิ่งทดแทนการทดสอบ E2E ของระบบชำระเงิน การเข้าสู่ระบบ หรือความถูกต้องครบถ้วนของข้อมูล เพราะ Agent ไม่ได้ให้ผลเหมือนเดิมทุกครั้งและอาจรายงานผิดพลาด จึงไม่ควรใช้ผลของ Agent เป็นเงื่อนไขขัดขวาง Pipeline ไม่รับประกันความครอบคลุม ไม่ใช่เครื่องมือทดสอบประสิทธิภาพหรือความปลอดภัยของแอป และยังต้องดูแล Brief กับ Trace ที่บันทึกไว้ให้สอดคล้องกับการเปลี่ยนแปลงของแอป [docs/scope.md](../../docs/scope.md)


> [!TIP]
> **กำลังทดสอบเว็บไซต์อยู่หรือไม่?** [web-agent-testers](https://github.com/pierridotite/web-agent-testers) ใช้ Claude Code เพื่อให้ Agent สวมบทบาทผู้ใช้จำลองบนเบราว์เซอร์เดสก์ท็อปและโทรศัพท์ แล้วแปลงแต่ละเส้นทางเป็นชุดทดสอบ Playwright

## เริ่มต้นใช้งาน

```bash
gh repo create my-testers --public --template pierridotite/mobile-agent-testers --clone
cd my-testers && ./setup.sh           # key pair + secrets + Claude token (Windows: .\setup.ps1)
gh workflow run agent-testers.yml     # demo: 2 Android + 2 iOS testers, ~20 min
bash scripts/collect.sh <run id>      # decrypts reports, writes runs/<id>/SUMMARY.md
```

จากนั้นทดสอบแอปของคุณเอง:

```bash
gh workflow run agent-testers.yml -f source_repo=you/app -f app_id=com.you.app \
  -f android_personas=anna,malik -f ios_personas=clara,jonas
```

หรือให้ Claude ตั้งค่าให้คุณ: `/plugin marketplace add pierridotite/mobile-agent-testers`, จากนั้น `/plugin install mobile-agent-testers@mobile-agent-testers`.

รายละเอียด Input ทั้งหมด (Build, Brief, รายงานบั๊ก, โมเดลราคาถูกกว่า, Build Argument และวิดีโอ) รวมถึง Framework ที่รองรับ: [docs/configuration.md](docs/configuration.md).

<details>
<summary>สิ่งที่พบในการทดสอบแอปตัวอย่าง</summary>

แอปตัวอย่างมี [บั๊กที่จงใจใส่ไว้ 11 รายการ](../../demo-app/BUGS.md) ใน [การทดสอบหนึ่งรอบ](../../docs/runs/) ผู้ทดสอบ 4 ตัวค้นพบ 9 รายการ (2–7 นาทีต่อ Agent รวมเวลาสร้าง Build ประมาณ 21 นาที) และพบปัญหาจริงที่ไม่ได้จงใจใส่ไว้ด้วย เช่น ปุ่มถูกแถบนำทางของ Android บังและข้อมูลหายเมื่อเปิดแอปใหม่ ค่าใช้จ่ายในการใช้โมเดลรวม $0.87 สำหรับทั้ง 4 ตัว

</details>

## ค่าใช้จ่าย เวลา และข้อจำกัด

วัดจาก Sonnet Agent ทั้ง 30 ตัวในการทดสอบที่เผยแพร่สองรอบที่ใหญ่ที่สุด ([LocalSend](../../docs/runs/localsend-20.md), [AnkiDroid](../../docs/runs/ankidroid-10.md)) โดยนับ Agent ทุกตัว:

- **ค่าใช้จ่ายในการใช้โมเดลต่อโทรศัพท์:** มัธยฐาน $0.27 เปอร์เซ็นไทล์ที่ 90 อยู่ที่ $0.48 สูงสุด $0.56 หลังจากปรับแคชและลดการใช้เครื่องมือในเดือนธันวาคม Agent เดิมของ LocalSend มีค่าใช้จ่ายตัวละ $0.14 ([รายละเอียดค่าใช้จ่าย](../../docs/runs/cost-2026-12.md)) หากใช้แพ็กเกจ Claude ค่าใช้จ่ายส่วนนี้จะถูกนับในโควตาแพ็กเกจแทน
- **เวลาที่ Agent ใช้ต่อโทรศัพท์:** มัธยฐาน 4 นาที เปอร์เซ็นไทล์ที่ 90 อยู่ที่ 8 นาที ยังไม่รวมเวลาสร้าง Build และเปิดอุปกรณ์แต่ละเครื่อง Runner ของ GitHub ใช้ฟรีสำหรับ Repository สาธารณะ ส่วน Repository ส่วนตัวจะนับเวลาของ macOS เป็นสิบเท่า
- **เงื่อนไขหยุด:** สูงสุด $3 และ 400 รอบการโต้ตอบต่อ Agent หยุดจับภาพหน้าจอเมื่อไม่มีสิ่งใหม่ติดต่อกัน 12 ภาพ จำกัด 120 นาทีต่อ Job และบล็อก Host ที่ระบุใน `block_hosts` จากภายในโทรศัพท์ ผลการทดสอบจะแจ้งเตือนเท่านั้น เว้นแต่คุณกำหนดเงื่อนไขให้ CI ล้มเหลว ([docs/ci.md](../../docs/ci.md))
- **การทดสอบซ้ำ:** ใช้ Persona เดิม 10 แบบสองรอบ มีค่าใช้จ่าย $2.19 และ $2.08 ตามลำดับ การเล่นซ้ำเส้นทางที่บันทึกไว้บน Build ที่ไม่เปลี่ยนแปลงให้ผลตรงกับที่บันทึก 137 จาก 140 ครั้ง รายงานที่เกิดจากการตั้งค่าการทดสอบ ไม่ใช่จากตัวแอป: LocalSend 4 จาก 103 รายการ, AnkiDroid 17 จาก 83 รายการ ยังไม่ได้วัดว่าการทดสอบสองรอบค้นพบบั๊กเดียวกันหรือไม่ ดูตัวเลขพร้อมรอบการทดสอบได้ที่ [บันทึกความน่าเชื่อถือ](../../docs/reliability.md)

ปัญหาที่พบบ่อยที่สุดและวิธีแสดงแต่ละกรณีบนหน้าผลการทดสอบ เพื่อไม่ให้ดูเหมือนผ่านโดยไม่มีการแจ้งเตือน: [docs/failure-modes.md](../../docs/failure-modes.md). การเล่นซ้ำเส้นทางของ Agent ยังอยู่ในขั้นทดลอง: LocalSend เล่นซ้ำสำเร็จในการลองครั้งแรก 4 จาก 10 เส้นทาง ส่วน AnkiDroid สำเร็จ 0 จาก 10 เพราะติดหน้าจอที่แสดงเฉพาะเมื่อเปิดแอปครั้งแรก

## ความปลอดภัยและข้อมูล

ระบบถือว่าแอปที่ทดสอบเป็นแอปที่ไม่น่าเชื่อถือโดยค่าเริ่มต้น Agent แต่ละตัวใช้ได้เฉพาะเครื่องมือที่ Brief อนุญาต (`adb` บน Emulator ชั่วคราวของตัวเอง สคริปต์จับภาพหน้าจอ และสคริปต์พิมพ์ข้อความ) และเขียนไฟล์ได้ภายใต้ `results/` เท่านั้น รายงาน ภาพหน้าจอ และ Trace จะถูกเข้ารหัสบน Runner ด้วย Public Key ของคุณ ส่วน Log สาธารณะแสดงเพียงจำนวนและสถานะ ไม่มีเซิร์ฟเวอร์และไม่ต้องเพิ่มอะไรลงในแอปของคุณ ดูองค์ประกอบและขอบเขตความเชื่อถือ: [docs/architecture.md](../../docs/architecture.md). การรายงานช่องโหว่: [SECURITY.md](../../SECURITY.md).

เครื่องมือนี้มีการทดสอบตัวเอง: ชุดทดสอบออฟไลน์ 587 รายการบน Python 3.9 และ 3.13 ทุกครั้งที่ Push โดยประมาณ 90 รายการตรวจขอบเขตเหล่านี้ (Symlink และ `..` ในไฟล์ Archive, XML Entity, การไม่ใส่ Secret ในคำสั่ง และเครื่องมือที่ Agent ได้รับอนุญาตให้ใช้) [docs/self-tests.md](../../docs/self-tests.md)

## แนวทางนำไปใช้งาน

1. **Shadow (ทดลองควบคู่):** เรียกใช้เองหรือตั้งเวลาให้ทดสอบ Release Build นอก Pipeline อ่านรายงานเพื่อประเมินว่าคุ้มกับค่าใช้จ่ายหรือไม่
2. **Triage (คัดกรองปัญหา):** เก็บ Persona ที่พบปัญหาจริง เขียน Brief สำหรับฟีเจอร์สำคัญ และสร้าง Issue จากปัญหาที่ตรวจสอบแล้ว ([scripts/draft_issues.py](../../scripts/draft_issues.py)).
3. **Compile และ Replay (แปลงและเล่นซ้ำ)** (Android, ขั้นทดลอง): บั๊กที่ควรเก็บไว้จะถูกแปลงเป็น [Maestro](https://maestro.dev) Flow ที่เล่นซ้ำได้โดยไม่ใช้โมเดล ([docs/replay.md](../../docs/replay.md)).

เวอร์ชันที่รองรับ (Python, ระดับ API ของ Emulator, iOS, Xcode, Maestro, Playwright, Claude Code) และวิธีอัปเดต: [docs/support.md](../../docs/support.md). เมื่อต้องการเลิกใช้ ให้ลบ Repository และ Secret ของมัน รายงาน ผลการค้นพบ และ Flow ที่ Compile แล้วจะยังอ่านได้โดยไม่ต้องใช้เครื่องมือนี้ ([ต้นทุนในการเลิกใช้](../../docs/support.md#exit-cost)).

## ความสามารถ

Persona แต่ละแบบสำรวจแอปเหมือนผู้ใช้ใหม่และรายงานอุปสรรคที่พบ พร้อมภาพหน้าจอที่มีหมายเลขกำกับ นอกจากนี้ยังทดสอบฟีเจอร์ตั้งแต่ต้นจนจบ ทำซ้ำบั๊กจากรายงาน เขียนข้อเสนอปรับปรุง เปรียบเทียบสองเวอร์ชัน หรือทดสอบเว็บไซต์บนโทรศัพท์ได้ เลือกหนึ่งรูปแบบต่อรอบโดยกำหนด Input ข้างต้น

<details>
<summary>รายละเอียดการใช้งานทั้ง 6 รูปแบบ</summary>

| รูปแบบการใช้งาน | ผลลัพธ์ที่ได้ |
|---|---|
| **สำรวจเหมือนผู้ใช้ใหม่** (ค่าเริ่มต้น) | Persona แต่ละแบบพยายามบรรลุเป้าหมายและรายงานอุปสรรค พร้อมภาพหน้าจอที่มีหมายเลขกำกับ |
| **ทดสอบฟีเจอร์ตั้งแต่ต้นจนจบ** | Brief ของคุณกำหนดให้ Agent ทุกตัวทดสอบกระบวนการครบถ้วน: แตะ ปัด พิมพ์ เปิดแอปใหม่ และ Deep Link โดย [การทดสอบ AnkiDroid](../../briefs/ankidroid.md) พบว่าช่อง Back ของบัตรคำใหม่ถูกแป้นพิมพ์บัง |
| **ทำซ้ำบั๊กจากรายงาน** | โทรศัพท์แต่ละเครื่องตอบว่าพบบั๊ก ไม่พบ หรือไม่แน่ชัด พร้อมภาพหน้าจอ ([Brief](../../briefs/reproduce.md)) |
| **รับรายงานข้อเสนอปรับปรุง** | จุดที่แต่ละ Persona ลังเล สิ่งที่คาดหวัง และสิ่งที่ควรปรับก่อน ([Brief](../../briefs/improve.md)) |
| **เปรียบเทียบสองเวอร์ชัน** | ใช้ Persona เดิมบนสอง Branch หรือ Build แล้วสรุปเป้าหมาย คะแนน และปัญหาลงในตารางเดียว ([วิธีใช้](../../docs/compare-versions.md)) |
| **ทดสอบเว็บไซต์บนโทรศัพท์** | ใช้ Persona เดิมในเบราว์เซอร์โทรศัพท์กับเว็บไซต์หรือเว็บแอปใดก็ได้ ทำงานบน Linux Runner ฟรี ([การตั้งค่า](docs/configuration.md)) |

</details>

ใช้โมเดลที่เข้ากันได้กับ Anthropic ได้ทุกตัว ตั้งแต่ Claude Haiku ไปจนถึง OpenRouter, DeepSeek, Kimi, GLM, MiniMax หรือ Qwen คุณภาพผลการตรวจขึ้นอยู่กับความสามารถของโมเดลในการอ่านภาพหน้าจอ ([docs/cheaper-models.md](../../docs/cheaper-models.md)). Maestro หรือ Appium รันชุดทดสอบที่คุณเขียน ส่วน Agent เหล่านี้ค้นหาปัญหาที่ไม่มีใครนึกถึง ([ดูการเปรียบเทียบ](../../docs/compare.md)).

## ดูทุกหน้าจอในแผนผังเดียว

<a href="https://pierridotite.github.io/mobile-agent-testers/"><img src="../../assets/dashboard.png" alt="แผนผัง LocalSend: ทุกหน้าจอแสดงเป็นการ์ด อ่านจากซ้ายไปขวาตั้งแต่เปิดแอป เส้นสีแยกตามผู้ทดสอบ เส้นประสำหรับจุดที่มีเพียงหุ่นยนต์เข้าถึง และภาพรวมทางขวา" width="100%"></a>

แสดงทุกหน้าจอที่ผู้ทดสอบเข้าถึง พร้อมเส้นทางสีประจำตัวและ Heat Map ของตำแหน่งที่แตะ เลือกอุปกรณ์ในเมนู Device เพื่อดูหน้าจอตามรูปทรงอุปกรณ์จริง (โทรศัพท์หรือแท็บเล็ต) และ Heat Map ของเครื่องนั้น แสดงความคิดเห็นบนหน้าจอ หรือแปลงปัญหาที่พบเป็นเงื่อนไขตรวจสอบได้

<p align="center"><a href="https://pierridotite.github.io/mobile-agent-testers/"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/demo-try-dark.svg"><img src="../../assets/demo-try-light.svg" alt="ลองใช้งานเดโมจริงในเบราว์เซอร์" width="190" height="54"></picture></a></p>

สำหรับผลการทดสอบของคุณเอง: `python3 scripts/dashboard.py runs/<id>`. ทำงานบนเครื่องของคุณและผลลัพธ์จะไม่ถูกส่งออกจากเครื่อง ([docs/dashboard.md](../../docs/dashboard.md)).

## เปลี่ยนทุกบั๊กเป็นชุดทดสอบ

ผู้ทดสอบที่ค้นพบบั๊กอาจเดินตามเส้นทางที่ไม่มีใครเขียนสคริปต์ไว้ ผู้ทดสอบ Android แต่ละตัวเก็บเส้นทางนี้เป็น Trace โดยตั้งชื่อแต่ละการแตะตามองค์ประกอบบนหน้าจอที่ถูกแตะ เมื่อใช้ `-f replay_path=true` จะเล่นซ้ำเส้นทางบนโทรศัพท์เครื่องเดิมทันทีหลัง Agent ทำงานเสร็จ โดยไม่ใช้โมเดล การเพิ่มเงื่อนไขตรวจสอบบนแผนผังทำให้บั๊กกลายเป็นส่วนหนึ่งของชุดทดสอบ: ผล Replay แสดง `bug` เมื่อยังพบปัญหา และ `fixed` เมื่อปัญหาหายไป ([docs/replay.md](../../docs/replay.md)).

Trace ใช้ Explore-Compile-Replay (ECR) ซึ่งเป็นรูปแบบเปิดที่ผมสร้างขึ้นเพื่อ Compile เส้นทางของ Agent เป็น [Maestro](https://maestro.dev) Flow ขณะนี้รองรับเฉพาะ Android เท่านั้น ECR มี Repository และบทความวิจัยของตัวเอง โดยวัดผลบน LocalSend จาก Trace ที่ผู้ทดสอบเหล่านี้บันทึกไว้: ไม่พบกรณี Regression ที่จงใจใส่ไว้แล้วผ่านการทดสอบ และการแก้ไขเพียงขั้นตอนเดียวได้รับการยอมรับใน 25 จาก 26 Trace ที่ใช้ไม่ได้หลังเปลี่ยนข้อความ

<p align="center">
<a href="https://doi.org/10.5281/zenodo.24565285"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/paper-button-dark.svg"><img src="../../assets/paper-button-light.svg" alt="อ่านบทความวิจัย ECR บน Zenodo" width="250" height="40"></picture></a>
<a href="https://github.com/pierridotite/explore-compile-replay"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/ecr-repo-button-dark.svg"><img src="../../assets/ecr-repo-button-light.svg" alt="เปิด Repository ของ ECR บน GitHub" width="250" height="40"></picture></a>
</p>

<details>
<summary>อ้างอิงบทความวิจัย (BibTeX)</summary>

```bibtex
@misc{raffalli2026ecr,
  title     = {Explore, Compile, Replay: Turning Persona-Driven Agent Explorations into Deterministic Tests},
  author    = {Raffalli, Pierre},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.24565285},
  url       = {https://doi.org/10.5281/zenodo.24565285},
  note      = {Preprint}
}
```

</details>

## ผลการทดสอบจริง

ทดสอบแอป Open Source โดยไม่ได้จงใจใส่บั๊กเพิ่ม บน [LocalSend](https://github.com/localsend/localsend) (Flutter, 100k ดาว) โทรศัพท์ 20 เครื่องใน 14 ภาษาพบบั๊กไม่ซ้ำกัน 46 รายการภายใน 69 นาที ค่าใช้จ่ายในการใช้โมเดล $4.62 มีหนึ่งปัญหาที่ทำให้ใช้งานต่อไม่ได้: บน iPhone SE ภาษาสวีเดน ที่ขนาดตัวอักษรใหญ่ที่สุด ไม่สามารถส่งข้อความได้เลย

<details>
<summary>ผลการทดสอบสามรอบ: LocalSend, AnkiDroid และแอปตัวอย่าง animations ของ Flutter</summary>

| แอป | โทรศัพท์ | สิ่งที่ Agent พบ | เวลาและค่าใช้จ่ายในการใช้โมเดล |
|---|---|---|---|
| [LocalSend](https://github.com/localsend/localsend) (Flutter, 100k ดาว) | 20 เครื่อง: Android 10, iOS 10, 14 ภาษา | บั๊กไม่ซ้ำกัน 46 รายการ มี 1 ปัญหาที่ทำให้ใช้งานต่อไม่ได้: iPhone SE ภาษาสวีเดน ที่ขนาดตัวอักษรใหญ่ที่สุดไม่สามารถส่งข้อความได้เลย | 69 นาที, $4.62 |
| [AnkiDroid](https://github.com/ankidroid/Anki-Android) (Kotlin, 12k ดาว, Release APK) | Android 10 เครื่อง | ปัญหาไม่ซ้ำกัน 43 รายการ รวมถึงปุ่มคำตอบแสดงเพียงครึ่งเดียวเมื่อใช้ขนาดตัวอักษร 200% และข้อความ "Get started" ยังเป็นภาษาอังกฤษในสามภาษา | ต่ำกว่า 10 นาที, $4.69 |
| [แอปตัวอย่าง animations ของ Flutter](https://github.com/flutter/packages/tree/main/packages/animations/example) | Android 1, iOS 1 | Agent ทั้งสองรายงานคำสะกดผิดเดียวกันโดยอิสระ และพบว่าแอปไม่รองรับการตั้งค่า Dark Mode | 19 นาที, $0.47 |

</details>

บั๊ก 34 จาก 46 รายการของ LocalSend ไม่เกี่ยวกับขนาดตัวอักษรหรือการช่วยการเข้าถึง (Accessibility) แต่เป็นขั้นตอนใช้งานที่ทำงานผิดพลาด ความล้มเหลวที่ไม่มีการแจ้งเตือน คำแปลที่ขาดหาย และการจัดวางหน้าจอแท็บเล็ต ดูภาพหน้าจอ ผลการค้นพบทั้งหมด และคำสั่งสำหรับทดสอบซ้ำ: [docs/examples.md](docs/examples.md).

**ทดสอบแอปของคุณแล้วหรือยัง?** [เพิ่มลงในรายการนี้](https://github.com/pierridotite/mobile-agent-testers/issues/new?template=show-your-app.yml): ระบุแอป โทรศัพท์ สิ่งที่ Agent พบ และลิงก์สาธารณะ (ผลการทดสอบของคุณ หรือ Issue ที่เปิดใน Repository ของแอป) แอปที่มีการรายงานบั๊กกลับไปยังโครงการต้นทางจะได้รับการจัดลำดับก่อน เมื่อแอปของคุณอยู่ในรายการแล้ว ให้ใส่ [Badge](../../docs/share.md#the-badge) ใน README ของคุณ

## ร่วมพัฒนา

[Issue ที่เปิดให้รับงาน](https://github.com/pierridotite/mobile-agent-testers/issues/9), บางรายการเป็น [งานเริ่มต้นที่เหมาะกับผู้ร่วมพัฒนามือใหม่](https://github.com/pierridotite/mobile-agent-testers/labels/good%20first%20issue): เช่น Persona ใหม่, Agent CLI ตัวอื่น, GitLab CI และงานแปลภาษา โปรดแสดงความคิดเห็นใน Issue ที่คุณรับ เพื่อป้องกันการทำงานซ้ำกัน [CONTRIBUTING.md](../../CONTRIBUTING.md) ระบุจุดเริ่มต้นและวิธีทดสอบออฟไลน์ของแต่ละงาน หาก Pull Request ของคุณได้รับการ Merge แล้ว หรือทดสอบกับแอปของคุณแล้ว [แบ่งปันผลงานได้ที่นี่](../../docs/share.md).

## เวอร์ชันที่มีบริการโฮสต์สำหรับทีม (กำลังศึกษา)

Workflow นี้จะยังคงฟรี เป็น Open Source และใช้งานได้อย่างครบถ้วน ผมกำลังศึกษาเวอร์ชันที่มีบริการโฮสต์สำหรับทีมที่มีแอปส่วนตัว โดยรวม macOS Runner (ใน Repository ส่วนตัว GitHub นับเวลา macOS เป็นสิบเท่า) และเว็บแดชบอร์ดสำหรับแชร์รายงานให้ทีมทั้งหมด รวมถึง Product Manager

สิ่งนี้จะช่วยทีมของคุณได้หรือไม่? [ตอบคำถามสามข้อ](https://github.com/pierridotite/mobile-agent-testers/issues/new?template=teams.yml) หรือ [ติดต่อผมทาง LinkedIn](https://www.linkedin.com/in/pierre-raffalli/). เคยใช้ทดสอบแอปของคุณแล้วหรือยัง? [บอกผมว่าพบอะไรและติดขัดตรงไหน](https://github.com/pierridotite/mobile-agent-testers/issues/new?template=usage-feedback.yml).

## ประวัติจำนวนดาว

<a href="https://star-history.com/#pierridotite/mobile-agent-testers&Date"><picture><source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=pierridotite/mobile-agent-testers&type=Date&theme=dark"><img src="https://api.star-history.com/svg?repos=pierridotite/mobile-agent-testers&type=Date" alt="กราฟประวัติจำนวนดาว"></picture></a>

## เครดิต

[Claude Code](https://docs.claude.com/en/docs/claude-code) ·
[AXe](https://github.com/cameroncooke/axe) ·
[android-emulator-runner](https://github.com/ReactiveCircus/android-emulator-runner)

## ผู้ร่วมพัฒนา

ขอขอบคุณทุกคนที่ร่วมพัฒนา หากต้องการช่วย [เริ่มต้นได้ที่นี่](../../CONTRIBUTING.md).

<a href="https://github.com/pierridotite/mobile-agent-testers/graphs/contributors"><img src="https://contrib.rocks/image?repo=pierridotite/mobile-agent-testers" alt="ผู้ร่วมพัฒนา" /></a>

สร้างโดย Pierre Raffalli · [LinkedIn](https://www.linkedin.com/in/pierre-raffalli/) · [GitHub](https://github.com/pierridotite) · สัญญาอนุญาต MIT
