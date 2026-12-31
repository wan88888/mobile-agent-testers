# ทดสอบแอปของคุณเอง

[English](../../../docs/configuration.md) · [简体中文](../../zh-CN/docs/configuration.md) · [日本語](../../ja/docs/configuration.md) · [Español](../../es/docs/configuration.md) · [Português](../../pt-BR/docs/configuration.md) · [Tiếng Việt](../../vi/docs/configuration.md) · [Türkçe](../../tr/docs/configuration.md) · [Deutsch](../../de/docs/configuration.md) · [हिन्दी](../../hi/docs/configuration.md) · [한국어](../../ko/docs/configuration.md) · [العربية](../../ar/docs/configuration.md) · [Русский](../../ru/docs/configuration.md) · [Bahasa Indonesia](../../id/docs/configuration.md) · [Italiano](../../it/docs/configuration.md) · [Svenska](../../sv/docs/configuration.md) · [Polski](../../pl/docs/configuration.md) · [Shqip](../../sq/docs/configuration.md) · [繁體中文](../../zh-TW/docs/configuration.md) · [मराठी](../../mr/docs/configuration.md) · ไทย

```bash
gh workflow run agent-testers.yml -f source_repo=you/app -f app_id=com.you.app \
  -f android_personas=anna,malik -f ios_personas=clara,jonas
```

| Input | |
|---|---|
| `source_repo`, `ref` | Repository และ Branch ของแอป (เว้นว่าง = Repository นี้) หากเป็น Repository ส่วนตัว ให้เพิ่ม Secret `SOURCE_REPO_TOKEN` ที่มีสิทธิ์อ่านอย่างเดียว |
| `app_dir`, `app_id` | โฟลเดอร์ของแอป, Android Package / iOS Bundle ID (หากอีกแพลตฟอร์มใช้ ID ต่างกัน ระบบจะอ่านจากแอปที่ Build แล้ว) |
| `android_personas`, `ios_personas` | ID จาก [personas.json](../../../personas.json) หนึ่งโทรศัพท์ต่อหนึ่ง ID, `all` หรือ `none` เพื่อข้ามแพลตฟอร์มนั้น มีให้เลือก 20 แบบ: 14 ภาษา, การอ่านจากขวาไปซ้าย, แท็บเล็ต, ตัวอักษรตั้งแต่ขนาดเล็กจนถึงขนาดใหญ่สุดสำหรับ Accessibility, เพิ่มคอนทราสต์, ลดการเคลื่อนไหว, ฟิลเตอร์สำหรับภาวะตาบอดสี และเครือข่ายที่ไม่เสถียร |
| `brief` | คำสั่งสำหรับ Agent: [AGENT_BRIEF.md](../../../AGENT_BRIEF.md) สำหรับการสำรวจ, [briefs/improve.md](../../../briefs/improve.md) สำหรับรายงานข้อเสนอปรับปรุง, [briefs/map.md](../../../briefs/map.md) สำหรับค้นหาทุกหน้าจอเพื่อสร้างแผนผังใน [แดชบอร์ด](../../../docs/dashboard.md) หรือ Brief ของคุณเองสำหรับฟีเจอร์หนึ่ง |
| `bug_report` | บั๊กที่ต้องการทำซ้ำแทนการสำรวจ: Issue (`owner/repo#123` หรือ URL ของ Issue) หรือขั้นตอนที่เขียนเป็นข้อความ Agent แต่ละตัวจะทำตามบนอุปกรณ์ของตัวเอง ([briefs/reproduce.md](../../../briefs/reproduce.md)) |
| `web_personas`, `web_url` | ID ของ Web Persona (`tom`, `amelie`, `lena`, `arjun`), `all` หรือ `none` (ค่าเริ่มต้น) และที่อยู่เว็บไซต์ที่ต้องการทดสอบ แพลตฟอร์มอื่นยังใช้ค่าเริ่มต้นเดิม ดังนั้นหากต้องการทดสอบเฉพาะเว็บ ให้ตั้ง `android_personas=none` และ `ios_personas=none` |
| `model`, `llm_base_url` | ค่าเริ่มต้นคือ `sonnet`, เลือก `haiku` เพื่อประหยัดค่าใช้จ่าย หรือใช้ API ที่เข้ากันได้กับ Anthropic โดยเก็บ Key ใน Secret `LLM_API_KEY`, หรือ `codex:<model>` สำหรับ Codex CLI บนทุกแพลตฟอร์มร่วมกับ Secret `OPENAI_API_KEY`, หรือ `gemini:<model>` สำหรับ Gemini CLI บนทุกแพลตฟอร์มร่วมกับ Secret `GEMINI_API_KEY`, หรือ `opencode:<provider>/<model>` สำหรับ OpenCode บนทุกแพลตฟอร์มร่วมกับ Secret `LLM_API_KEY` ([docs/cheaper-models.md](../../../docs/cheaper-models.md)) |
| `framework` | `auto` (ค่าเริ่มต้น) หรือระบุให้ใช้ Framework ใด Framework หนึ่งด้านล่าง |
| `android_build` + `apk_path`, `ios_build` + `ios_app_path` | คำสั่ง Build ของคุณเอง หรือดาวน์โหลดแอปที่ Build ไว้แล้ว (Path เทียบกับ `app_dir`) |
| `build_args` | อาร์กิวเมนต์เพิ่มเติมสำหรับการ Build อัตโนมัติทั้งสองแพลตฟอร์ม เช่น `--dart-define=API_URL=https://staging.example.com` สำหรับ Flutter (อาร์กิวเมนต์ Gradle และ xcodebuild สำหรับ Framework อื่น) ให้เก็บ Key ใน Secret `BUILD_ARGS` เพราะ Input ของรอบทดสอบใน Repository สาธารณะจะเป็นข้อมูลสาธารณะ โค้ด Build ของแอปเองก็สามารถอ่าน Secret นั้นได้ จึงควรใช้ Key อายุสั้นหรือ Key สำหรับ Staging เท่านั้น ไม่ใช้ Key อายุยาว |
| `block_hosts` | Host สำหรับ Analytics ที่จะถูกบล็อกระหว่างทดสอบ |
| `record_video` | บันทึกวิดีโอหน้าจอของโทรศัพท์แต่ละเครื่อง โดยเข้ารหัสพร้อมรายงาน |
| `replay_path` | ขั้นทดลอง เฉพาะ Android: หลัง Agent แต่ละตัวทำงานเสร็จ จะเล่นซ้ำเส้นทางของมันบนโทรศัพท์เครื่องเดิมโดยไม่ใช้โมเดล ([docs/replay.md](../../../docs/replay.md)) |
| `replay_traces`, `replay_times` | ขั้นทดลอง เฉพาะ Android: ไม่ใช้ Agent นำ Trace ที่เก็บในโฟลเดอร์ของ Repository มาเล่นซ้ำรายการละ `replay_times` ครั้ง (ค่าเริ่มต้น 20 ครั้ง) บนโทรศัพท์ของแต่ละ Persona โดยไม่ใช้โมเดล ([docs/replay.md](../../../docs/replay.md#replay-kept-traces-many-times)) |
| `map` | ขั้นทดลอง เฉพาะ Android: สร้างแผนผังทุกหน้าจอก่อน `robot`: หุ่นยนต์ที่ไม่ใช้โมเดล ฟรี `robot+agent`: ใช้หุ่นยนต์ก่อน แล้วใช้ Agent เฉพาะกับฟอร์มที่หุ่นยนต์ผ่านไม่ได้ `robot+haiku`: เหมือนกัน แต่ใช้ Haiku ก่อน และใช้โมเดลของคุณเมื่อ Haiku เปิดหน้าจอใหม่ไม่ได้เท่านั้น `changes`: ไม่ใช้โมเดล ตรวจสิ่งที่เปลี่ยนจากแผนผังที่เก็บไว้ และเล่นซ้ำ Trace ที่เก็บไว้หนึ่งครั้ง ใช้ Persona เดียว ([docs/dashboard.md](../../../docs/dashboard.md)) |

**รองรับได้ทันที** (ตรวจหาอัตโนมัติ):

| Framework | Android | iOS Simulator |
|---|---|---|
| Flutter | `flutter build apk --debug` | `flutter build ios --simulator` |
| React Native / Expo | Gradle release | Xcode, arm64 |
| Native Kotlin / Java, Swift / Objective-C | Gradle debug | Xcode, arm64 |
| Kotlin Multiplatform | Gradle debug | โปรเจกต์ Xcode ของแอป iOS |
| Capacitor / Ionic | Gradle debug หลัง `cap sync` | Xcode หลัง `cap sync` |
| NativeScript (beta) | `ns build android` (debug) | `ns build ios` (simulator) |
| .NET MAUI (beta) | `dotnet publish` | `dotnet build` สำหรับ `iossimulator-arm64` |
| อื่น ๆ | `android_build` + `apk_path` | `ios_build` + `ios_app_path` |

Agent อ่านหน้าจอจากภาพหน้าจอและ Accessibility Tree จึงใช้กับ UI Toolkit ใดก็ได้ Widget ที่มีป้ายกำกับ (Flutter `Semantics`, `contentDescription`, `accessibilityLabel`) ช่วยให้ Agent ระบุจุดแตะได้แม่นยำยิ่งขึ้น
