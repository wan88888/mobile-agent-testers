# तुमचे स्वतःचे ॲप टेस्ट करा

[English](../../../docs/configuration.md) · [简体中文](../../zh-CN/docs/configuration.md) · [日本語](../../ja/docs/configuration.md) · [Español](../../es/docs/configuration.md) · [Português](../../pt-BR/docs/configuration.md) · [Tiếng Việt](../../vi/docs/configuration.md) · [Türkçe](../../tr/docs/configuration.md) · [Deutsch](../../de/docs/configuration.md) · [हिन्दी](../../hi/docs/configuration.md) · [한국어](../../ko/docs/configuration.md) · [العربية](../../ar/docs/configuration.md) · [Русский](../../ru/docs/configuration.md) · [Bahasa Indonesia](../../id/docs/configuration.md) · [Italiano](../../it/docs/configuration.md) · [Svenska](../../sv/docs/configuration.md) · [Polski](../../pl/docs/configuration.md) · [Shqip](../../sq/docs/configuration.md) · [繁體中文](../../zh-TW/docs/configuration.md) · मराठी · [ไทย](../../th/docs/configuration.md)

```bash
gh workflow run agent-testers.yml -f source_repo=you/app -f app_id=com.you.app \
  -f android_personas=anna,malik -f ios_personas=clara,jonas
```

| Input | |
|---|---|
| `source_repo`, `ref` | ॲपचा repo आणि branch (रिकामे = हाच repo). खाजगी repo: फक्त वाचता येणारा `SOURCE_REPO_TOKEN` secret जोडा |
| `app_dir`, `app_id` | ॲपचा folder, Android package / iOS bundle id (दुसरा platform वेगळा id वापरत असेल तर तो त्याच्या build झालेल्या ॲपमधून वाचला जातो) |
| `android_personas`, `ios_personas` | [personas.json](../../../personas.json) मधील ids, प्रत्येकाला एक फोन, `all`, किंवा एखादा platform वगळायचा असल्यास `none`. 20 तयार आहेत: 14 भाषा, उजवीकडून डावीकडे, टॅबलेट, लहान ते सर्वात मोठ्या accessibility साइझपर्यंत टेक्स्ट, वाढवलेला contrast, कमी केलेली motion, रंगांधळेपणाचा filter आणि अधूनमधून तुटणारे नेटवर्क |
| `brief` | एजंटसाठी सूचना: फिरून पाहण्यासाठी [AGENT_BRIEF.md](../../../AGENT_BRIEF.md), सुधारणा रिपोर्टसाठी [briefs/improve.md](../../../briefs/improve.md), [डॅशबोर्ड](../../../docs/dashboard.md) च्या नकाशासाठी प्रत्येक स्क्रीन शोधणारा [briefs/map.md](../../../briefs/map.md), किंवा एका फीचरसाठी तुमचा स्वतःचा |
| `bug_report` | फिरून पाहण्याऐवजी पुन्हा घडवून पाहायचा बग: एक issue (`owner/repo#123` किंवा त्याची URL) किंवा पायऱ्या टेक्स्ट म्हणून. प्रत्येक एजंट तो त्याच्या स्वतःच्या डिव्हाइसवर तपासतो ([briefs/reproduce.md](../../../briefs/reproduce.md)) |
| `web_personas`, `web_url` | वेब personas चे ids (`tom`, `amelie`, `lena`, `arjun`), `all`, किंवा `none` (डिफॉल्ट), आणि टेस्ट करायच्या साइटचा पत्ता. बाकीचे platforms त्यांच्या डिफॉल्टवर राहतात, म्हणून फक्त वेबच्या रनसाठी `android_personas=none` आणि `ios_personas=none` द्या. |
| `model`, `llm_base_url` | डिफॉल्ट `sonnet`, कमी खर्चासाठी `haiku`, किंवा `LLM_API_KEY` secret मध्ये key असलेला कोणताही Anthropic-compatible API, किंवा `OPENAI_API_KEY` secret सह प्रत्येक platform वर Codex CLI साठी `codex:<model>`, किंवा `GEMINI_API_KEY` secret सह प्रत्येक platform वर Gemini CLI साठी `gemini:<model>`, किंवा `LLM_API_KEY` secret सह प्रत्येक platform वर OpenCode साठी `opencode:<provider>/<model>` ([docs/cheaper-models.md](../../../docs/cheaper-models.md)) |
| `framework` | `auto` (डिफॉल्ट) किंवा खालीलपैकी एक framework सक्तीने निवडा |
| `android_build` + `apk_path`, `ios_build` + `ios_app_path` | तुमची स्वतःची build command, किंवा आधीच build झालेल्या ॲपचा download (paths `app_dir` पासून मोजले जातात) |
| `build_args` | दोन्ही platforms च्या आपोआप होणाऱ्या build साठी जादा arguments, जसे Flutter साठी `--dart-define=API_URL=https://staging.example.com` (इतरांसाठी Gradle आणि xcodebuild arguments). Keys एका `BUILD_ARGS` secret मध्ये ठेवा: सार्वजनिक repo वर run inputs सगळ्यांना दिसतात. ॲपचा स्वतःचा build code सुद्धा तो secret वाचू शकतो, म्हणून कमी काळ चालणारी किंवा staging key वापरा, दीर्घकाळ चालणारी कधीही नाही |
| `block_hosts` | टेस्ट दरम्यान बंद केलेले analytics hosts |
| `record_video` | प्रत्येक फोनचे screen recording, रिपोर्टसोबत encrypt केलेले |
| `replay_path` | प्रायोगिक, Android: प्रत्येक एजंटनंतर, त्याचा मार्ग त्याच फोनवर मॉडेलशिवाय replay होतो ([docs/replay.md](../../../docs/replay.md)) |
| `replay_traces`, `replay_times` | प्रायोगिक, Android: एजंट नाही. repo च्या एका folder मध्ये जपलेले traces प्रत्येकी `replay_times` वेळा (डिफॉल्ट 20) प्रत्येक persona च्या फोनवर, मॉडेलशिवाय replay होतात ([docs/replay.md](../../../docs/replay.md#replay-kept-traces-many-times)) |
| `map` | प्रायोगिक, Android: आधी प्रत्येक स्क्रीनचा नकाशा. `robot`: मॉडेल नसलेला रोबोट, मोफत. `robot+agent`: रोबोट, मग फक्त तो पार करू न शकलेल्या forms साठी एजंट. `robot+haiku`: तसेच, आधी Haiku आणि Haiku ने काहीच नवीन उघडले नाही तरच तुमचे मॉडेल. `changes`: मॉडेल नाही, जपलेल्या नकाशानंतर काय बदलले ते, आणि जपलेले traces एकदा replay. एकच persona वापरा ([docs/dashboard.md](../../../docs/dashboard.md)) |

**थेट समर्थित** (आपोआप ओळखले जाते):

| Framework | Android | iOS Simulator |
|---|---|---|
| Flutter | `flutter build apk --debug` | `flutter build ios --simulator` |
| React Native / Expo | Gradle release | Xcode, arm64 |
| नेटिव्ह Kotlin / Java, Swift / Objective-C | Gradle debug | Xcode, arm64 |
| Kotlin Multiplatform | Gradle debug | iOS ॲपचा Xcode project |
| Capacitor / Ionic | `cap sync` नंतर Gradle debug | `cap sync` नंतर Xcode |
| NativeScript (beta) | `ns build android` (debug) | `ns build ios` (simulator) |
| .NET MAUI (beta) | `dotnet publish` | `iossimulator-arm64` साठी `dotnet build` |
| इतर काहीही | `android_build` + `apk_path` | `ios_build` + `ios_app_path` |

एजंट स्क्रीनशॉट आणि accessibility tree वरून स्क्रीन वाचतात, म्हणून कोणतेही UI
toolkit चालते. नाव दिलेले widgets (Flutter `Semantics`, `contentDescription`,
`accessibilityLabel`) त्यांना टॅप करण्यासाठी अधिक अचूक जागा देतात.
