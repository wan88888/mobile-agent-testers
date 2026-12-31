<div align="center">

<img src="../../assets/logo.svg" alt="" width="96" height="96">

# mobile-agent-testers

**GitHub च्या मोफत runners वर, 20 वेगवेगळ्या फोनवर 20 AI टेस्टर, एकाच वेळी.**

[![Tests](https://github.com/pierridotite/mobile-agent-testers/actions/workflows/tests.yml/badge.svg)](https://github.com/pierridotite/mobile-agent-testers/actions/workflows/tests.yml)
[![Stars](https://img.shields.io/github/stars/pierridotite/mobile-agent-testers?style=flat)](https://github.com/pierridotite/mobile-agent-testers/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](../../LICENSE)
![iOS + Android](https://img.shields.io/badge/platforms-iOS%20%2B%20Android-blue)
![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-orange)
[![Paper](https://img.shields.io/badge/paper-Explore--Compile--Replay-18181B)](https://doi.org/10.5281/zenodo.24565285)

**[उदाहरणे](docs/examples.md)** · **[डॅशबोर्ड डेमो](https://pierridotite.github.io/mobile-agent-testers/)** · **[तुलना](../../docs/compare.md)** · **[FAQ](docs/faq.md)** · **[Personas](../../personas.json)** · **[योगदान](../../CONTRIBUTING.md)**

<sub>[English](../../README.md) · [简体中文](../zh-CN/README.md) · [日本語](../ja/README.md) · [Español](../es/README.md) · [Português](../pt-BR/README.md) · [Tiếng Việt](../vi/README.md) · [Türkçe](../tr/README.md) · [Deutsch](../de/README.md) · [हिन्दी](../hi/README.md) · [한국어](../ko/README.md) · [العربية](../ar/README.md) · [Русский](../ru/README.md) · [Bahasa Indonesia](../id/README.md) · [Italiano](../it/README.md) · [Svenska](../sv/README.md) · [Polski](../pl/README.md) · [Shqip](../sq/README.md) · [繁體中文](../zh-TW/README.md) · मराठी · [ไทย](../th/README.md)</sub>

<sub>ECR वर बनलेल्या agent testers चा भाग: **mobile-agent-testers** · [web-agent-testers](https://github.com/pierridotite/web-agent-testers) · [Explore-Compile-Replay](https://github.com/pierridotite/explore-compile-replay) · [मुख्य पान](https://pierridotite.github.io/explore-compile-replay/)</sub>

<a href="https://www.linkedin.com/in/pierre-raffalli/"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/linkedin-follow-dark.svg"><img src="../../assets/linkedin-follow-light.svg" alt="LinkedIn वर Pierre Raffalli ला फॉलो करा" width="250" height="40"></picture></a>
<a href="https://doi.org/10.5281/zenodo.24565285"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/paper-button-dark.svg"><img src="../../assets/paper-button-light.svg" alt="Zenodo वर ECR पेपर वाचा" width="250" height="40"></picture></a><br>
<a href="https://trendshift.io/repositories/371956?utm_source=trendshift-badge&amp;utm_medium=badge&amp;utm_campaign=badge-trendshift-371956" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/trendshift/repositories/371956/daily?language=Python" alt="pierridotite%2Fmobile-agent-testers | Trendshift" width="250" height="55"/></a>
<a href="https://trendshift.io/repositories/371956?utm_source=trendshift-badge&amp;utm_medium=badge&amp;utm_campaign=badge-trendshift-371956" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/trendshift/repositories/371956/daily" alt="pierridotite%2Fmobile-agent-testers | Trendshift" width="250" height="55"/></a>

</div>

<p align="center"><a href="../../assets/launch-video.mp4"><img src="../../assets/launch-video.gif" alt="लाँच व्हिडिओ, 26 सेकंद. आधी, एकाच वेळी LocalSend वापरणाऱ्या 20 AI टेस्टरच्या खऱ्या स्क्रीन रेकॉर्डिंग: 14 भाषांमध्ये 10 Android emulators आणि 10 iOS Simulators, प्रत्येक फोनवर त्याने किती issues नोंदवले ते, एकूण 103. मग डेमो ॲपचा डॅशबोर्डवरचा नकाशा: प्रत्येक स्क्रीन, प्रत्येक टेस्टरसाठी एक रंगीत मार्ग, टेस्टमध्ये बदललेला एक बग, आणि मॉडेलशिवाय पुन्हा चालवलेला एक मार्ग. व्हिडिओ आवाजासह उघडतो." width="100%"></a><br>

**थोडक्यात.** प्रत्येक टेस्टर हा GitHub Actions वर स्वतःचा Android emulator किंवा iOS Simulator असलेला एक Claude Code एजंट आहे. तो एक persona साकारतो (सर्वात मोठ्या टेक्स्ट साइझवर स्वीडिशमधला iPhone SE, 200% वरचा Pixel 7, जर्मनमधला iPad, उजवीकडून डावीकडे लिहिली जाणारी अरबी...), तुमचे ॲप नवीन वापरकर्त्यासारखे वापरतो किंवा तुम्ही दाखवलेले फीचर तपासतो, आणि स्क्रीनशॉटसह बग रिपोर्ट लिहितो. कोणी टेस्ट करायचा विचारही केला नाही ते तो शोधतो. Flutter, React Native, Expo, नेटिव्ह Kotlin आणि Swift, Kotlin Multiplatform, Capacitor आणि .NET MAUI.

**हे काय नाही.** payments, login किंवा data integrity च्या E2E टेस्टची जागा हे घेत नाही: एजंटचे रन deterministic नसतात आणि एखादा निष्कर्ष चुकीचा असू शकतो, म्हणून त्यांना non-blocking ठेवा. पूर्ण coverage ची हमी नाही, तुमच्या ॲपची performance किंवा security टेस्ट नाही, आणि देखभालीशिवाय चालणारेही नाही: briefs आणि जपलेले traces तुमच्या ॲपनुसार बदलावे लागतात. [docs/scope.md](../../docs/scope.md)


> [!TIP]
> **वेबसाइट टेस्ट करताय?** [web-agent-testers](https://github.com/pierridotite/web-agent-testers) Claude Code मधून desktop आणि फोन browsers मध्ये persona टेस्टर चालवते, आणि प्रत्येक मार्गाची Playwright टेस्ट बनवते.

## झटपट सुरुवात

```bash
gh repo create my-testers --public --template pierridotite/mobile-agent-testers --clone
cd my-testers && ./setup.sh           # key pair + secrets + Claude token (Windows: .\setup.ps1)
gh workflow run agent-testers.yml     # demo: 2 Android + 2 iOS testers, ~20 min
bash scripts/collect.sh <run id>      # decrypts reports, writes runs/<id>/SUMMARY.md
```

मग तुमच्या स्वतःच्या ॲपवर:

```bash
gh workflow run agent-testers.yml -f source_repo=you/app -f app_id=com.you.app \
  -f android_personas=anna,malik -f ios_personas=clara,jonas
```

किंवा Claude ला तुमच्यासाठी सेटअप करू द्या: `/plugin marketplace add pierridotite/mobile-agent-testers`, मग `/plugin install mobile-agent-testers@mobile-agent-testers`.

प्रत्येक input (builds, briefs, बग रिपोर्ट, स्वस्त मॉडेल, build arguments, व्हिडिओ) आणि समर्थित frameworks: [docs/configuration.md](docs/configuration.md).

<details>
<summary>डेमो रनला काय सापडते</summary>

डेमो ॲपमध्ये [जाणूनबुजून ठेवलेले 11 बग](../../demo-app/BUGS.md) आहेत. [एका रनमध्ये](../../docs/runs/), 4 डेमो टेस्टरना त्यापैकी 9 सापडले (प्रत्येक एजंटला 2 ते 7 मिनिटे, संपूर्ण रनला builds धरून सुमारे 21 मिनिटे), शिवाय कोणी न ठेवलेले खरे issues (Android च्या nav bar खाली गेलेले एक बटण, relaunch नंतर कोणताही data न राहणे). मॉडेल वापर: चौघांसाठी $0.87.

</details>

## खर्च, वेळ आणि मर्यादा

प्रकाशित झालेल्या दोन सर्वात मोठ्या रनमधील ([LocalSend](../../docs/runs/localsend-20.md), [AnkiDroid](../../docs/runs/ankidroid-10.md)) 30 Sonnet एजंटवर मोजलेले, प्रत्येक एजंट मोजून:

- **प्रति फोन मॉडेल वापर:** median $0.27, 90th percentile $0.48, सर्वाधिक $0.56. डिसेंबरमधील cache आणि tool कपातीनंतर, त्याच LocalSend एजंटचा खर्च प्रत्येकी $0.14 आहे ([खर्चाचे पान](../../docs/runs/cost-2026-12.md)). Claude subscription वर हे बिलाऐवजी तुमच्या plan मधून मोजले जाते.
- **प्रति फोन एजंटचा वेळ:** median 4 मिनिटे, 90th percentile 8 मिनिटे, शिवाय build आणि प्रत्येक डिव्हाइसचा boot. सार्वजनिक repos साठी GitHub चे runners मोफत आहेत; खाजगी repo वर macOS ची मिनिटे दहापट मोजली जातात.
- **थांबण्याचे नियम:** प्रत्येक एजंटला जास्तीत जास्त $3 आणि 400 turns, सलग 12 स्क्रीनशॉटमध्ये काहीच नवीन नसेल तर पुढे स्क्रीनशॉट नाहीत, प्रत्येक job ला 120 मिनिटे, आणि `block_hosts` मध्ये दिलेले hosts फोनच्या आतच बंद. रन फक्त इशारा देतो, जोपर्यंत तुम्ही तो कशामुळे लाल व्हावा ते ठरवत नाही ([docs/ci.md](../../docs/ci.md)).
- **पुन्हा पुन्हा केलेले रन:** तेच 10 personas दोनदा चालवल्यावर खर्च $2.19 आणि $2.08; न बदललेल्या build वर पुन्हा चालवलेल्या जपलेल्या मार्गांनी 140 पैकी 137 वेळा जे रेकॉर्ड केले तेच दिले; ॲपमुळे नव्हे तर टेस्ट सेटअपमुळे आलेले रिपोर्ट: LocalSend वर 103 पैकी 4, AnkiDroid वर 83 पैकी 17. दोन रनना तेच बग सापडतात का हे अजून मोजलेले नाही. प्रत्येक आकडा त्याच्या रनसह: [reliability ledger](../../docs/reliability.md).

सर्वात जास्त वेळा काय बिघडते, आणि प्रत्येक प्रकार गुपचूप pass होण्याऐवजी रनच्या पानावर कसा दिसतो: [docs/failure-modes.md](../../docs/failure-modes.md). एजंटच्या मार्गाचे replay प्रायोगिक आहेत: LocalSend वर 10 पैकी 4 पहिल्याच वेळी replay झाले, AnkiDroid वर 10 पैकी 0, कारण तिथे फक्त पहिल्या launch ला दिसणारी एक स्क्रीन त्यांना अडवते.

## सुरक्षा आणि data

टेस्ट होणारे ॲप अविश्वसनीय मानले जाते. प्रत्येक एजंट फक्त त्याच्या brief मधील tools वापरू शकतो (त्याच्या स्वतःच्या, वापरून टाकून देण्याच्या emulator वर `adb`, एक स्क्रीनशॉट script, एक टायपिंग script) आणि फक्त `results/` खाली लिहू शकतो. रिपोर्ट, स्क्रीनशॉट आणि traces runner वरच तुमच्या public key ने encrypt केले जातात; सार्वजनिक log मध्ये फक्त संख्या आणि statuses दिसतात. कोणताही server नाही आणि तुमच्या ॲपमध्ये काहीही जोडले जात नाही. घटक आणि trust boundaries: [docs/architecture.md](../../docs/architecture.md). vulnerability कळवणे: [SECURITY.md](../../SECURITY.md).

हे tool स्वतःलाही टेस्ट करते: प्रत्येक push वर Python 3.9 आणि 3.13 वर 587 offline टेस्ट, त्यापैकी सुमारे 90 याच boundaries वर (archives मधील symlinks आणि `..`, XML entities, command lines पासून दूर ठेवलेले secrets, एजंटना परवानगी असलेले tools). [docs/self-tests.md](../../docs/self-tests.md)

## हे स्वीकारताना

1. **Shadow:** ते हाताने किंवा schedule वर release build वर, तुमच्या pipeline च्या बाहेर चालवा. रिपोर्ट वाचा आणि ते खर्चाच्या लायकीचे आहेत का ते ठरवा.
2. **Triage:** खरे issues शोधणारे personas ठेवा, तुमच्या मुख्य फीचर्ससाठी brief लिहा, आणि खात्री झालेल्या निष्कर्षांचे issues बनवा ([scripts/draft_issues.py](../../scripts/draft_issues.py)).
3. **Compile आणि replay** (Android, प्रायोगिक): ठेवण्यासारखा बग एक [Maestro](https://maestro.dev) flow बनतो जो मॉडेलशिवाय replay होतो ([docs/replay.md](../../docs/replay.md)).

समर्थित versions (Python, emulator API levels, iOS, Xcode, Maestro, Playwright, Claude Code) आणि update कसे करायचे: [docs/support.md](../../docs/support.md). काढून टाकायचे असल्यास repo आणि त्याचे secrets delete करा; रिपोर्ट, निष्कर्ष आणि compile केलेले flows त्याच्याशिवायही वाचता येतात ([exit cost](../../docs/support.md#exit-cost)).

## हे काय करते

प्रत्येक persona तुमचे ॲप नवीन वापरकर्त्यासारखे फिरून पाहतो आणि क्रमांक दिलेल्या स्क्रीनशॉटसह, काय आड येते ते नोंदवतो. एखादा रन एक फीचर सुरुवातीपासून शेवटपर्यंत तपासू शकतो, बग रिपोर्टमधील बग पुन्हा घडवून पाहू शकतो, सुधारणा रिपोर्ट लिहू शकतो, दोन versions ची तुलना करू शकतो किंवा फोनवर वेबसाइट टेस्ट करू शकतो. प्रत्येक रनमध्ये एक वापर, वरच्या inputs ने ठरवलेला.

<details>
<summary>सहा वापर, एकेक करून</summary>

| वापर | तुम्हाला काय मिळते |
|---|---|
| **नवीन वापरकर्त्यांसारखे फिरून पाहणे** (डिफॉल्ट) | प्रत्येक persona आपले ध्येय गाठायचा प्रयत्न करतो आणि क्रमांक दिलेल्या स्क्रीनशॉटसह काय आड येते ते नोंदवतो. |
| **एक फीचर सुरुवातीपासून शेवटपर्यंत चालवणे** | तुमचा brief प्रत्येक एजंटला संपूर्ण mechanic मधून नेतो: taps, swipes, टायपिंग, relaunches, deep links. [AnkiDroid च्या](../../briefs/ankidroid.md) brief ला नवीन कार्डचे Back field keyboard मागे लपलेले सापडले. |
| **बग रिपोर्ट पुन्हा घडवून पाहणे** | प्रत्येक फोन स्क्रीनशॉटसह हो, नाही किंवा अस्पष्ट असे उत्तर देतो ([brief](../../briefs/reproduce.md)). |
| **सुधारणा रिपोर्ट मिळवणे** | प्रत्येक persona कुठे अडखळला, त्याला काय अपेक्षित होते, आधी काय बदलायचे ([brief](../../briefs/improve.md)). |
| **दोन versions ची तुलना** | तेच personas दोन branches किंवा builds वर, मग ध्येये, गुण आणि issues यांचे एक टेबल ([कसे](../../docs/compare-versions.md)). |
| **फोनवर वेबसाइट टेस्ट करणे** | तेच personas फोनच्या browser मध्ये, कोणत्याही साइट किंवा वेब ॲपवर. हे मोफत Linux runners वर चालते ([configuration](docs/configuration.md)). |

</details>

कोणतेही Anthropic-compatible मॉडेल चालते, Claude Haiku पासून OpenRouter, DeepSeek, Kimi, GLM, MiniMax किंवा Qwen पर्यंत; निष्कर्ष मॉडेल स्क्रीनशॉट किती नीट वाचते तितकेच चांगले असतात ([docs/cheaper-models.md](../../docs/cheaper-models.md)). Maestro किंवा Appium तुम्ही लिहिलेल्या टेस्ट चालवतात; हे एजंट कोणी टेस्ट करायचा विचारही केला नाही ते शोधतात ([तुलना कशी आहे](../../docs/compare.md)).

## प्रत्येक स्क्रीन एकाच नकाशावर पाहा

<a href="https://pierridotite.github.io/mobile-agent-testers/"><img src="../../assets/dashboard.png" alt="LocalSend चा नकाशा: प्रत्येक स्क्रीन एक कार्ड, launch पासून डावीकडून उजवीकडे वाचायचे, प्रत्येक टेस्टरसाठी एक रंगीत रेषा, फक्त रोबोट गेला तिथे तुटक रेषा, उजवीकडे एक आढावा" width="100%"></a>

टेस्टर पोहोचलेली प्रत्येक स्क्रीन, प्रत्येकाचा मार्ग त्याच्या स्वतःच्या रंगात आणि त्यांनी कुठे टॅप केले याचा heat map. एखाद्या डिव्हाइसच्या आकारात (फोन किंवा टॅबलेट) स्क्रीन आणि त्याचा स्वतःचा heat map पाहण्यासाठी Device मेन्यूमधून ते डिव्हाइस निवडा. एखाद्या स्क्रीनवर comment करा, किंवा त्यावरील चुकीचे एका check मध्ये बदला.

<p align="center"><a href="https://pierridotite.github.io/mobile-agent-testers/"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/demo-try-dark.svg"><img src="../../assets/demo-try-light.svg" alt="तुमच्या browser मध्ये लाइव्ह डेमो वापरून पाहा" width="190" height="54"></picture></a></p>

तुमच्या स्वतःच्या रनवर: `python3 scripts/dashboard.py runs/<id>`. हे तुमच्या मशीनवर चालते आणि निकाल कधीही त्याबाहेर जात नाहीत ([docs/dashboard.md](../../docs/dashboard.md)).

## प्रत्येक बग एक टेस्ट बनतो

बग शोधणारा टेस्टर असा मार्ग घेतो जो कोणत्याही script ने लिहिला नसता. प्रत्येक Android टेस्टर तो मार्ग एका trace म्हणून ठेवतो, ज्यात प्रत्येक टॅपला बोटाखालच्या element चे नाव दिलेले असते. `-f replay_path=true` दिल्यास, तो मार्ग एजंटनंतर लगेच त्याच फोनवर, मॉडेलशिवाय replay होतो. नकाशावर जोडलेला check त्या बगला टेस्टचा भाग बनवतो: बग असेपर्यंत replay `bug` सांगतो आणि तो गेल्यावर `fixed` ([docs/replay.md](../../docs/replay.md)).

हे traces Explore-Compile-Replay (ECR) पद्धतीने बनतात, हा माझा open format आहे जो एजंटचा मार्ग एका [Maestro](https://maestro.dev) flow मध्ये compile करतो. सध्या फक्त Android. ECR ची स्वतःची repository आणि एक पेपर आहे, जो या टेस्टरनी रेकॉर्ड केलेल्या traces सह LocalSend वर मोजलेला आहे: टाकलेली कोणतीही regression हिरव्या रंगात संपली नाही, आणि मजकूर बदलल्यामुळे तुटलेल्या 26 पैकी 25 traces साठी एका पायरीची दुरुस्ती स्वीकारली गेली.

<p align="center">
<a href="https://doi.org/10.5281/zenodo.24565285"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/paper-button-dark.svg"><img src="../../assets/paper-button-light.svg" alt="Zenodo वर ECR पेपर वाचा" width="250" height="40"></picture></a>
<a href="https://github.com/pierridotite/explore-compile-replay"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/ecr-repo-button-dark.svg"><img src="../../assets/ecr-repo-button-light.svg" alt="GitHub वर ECR repository उघडा" width="250" height="40"></picture></a>
</p>

<details>
<summary>पेपरचा संदर्भ द्या (BibTeX)</summary>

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

## खरे रन

open-source ॲप्स, ज्यात काहीही मुद्दाम ठेवलेले नाही. [LocalSend](https://github.com/localsend/localsend) वर (Flutter, 100k stars), 14 भाषांमधील 20 फोनना 69 मिनिटांत 46 वेगवेगळे बग सापडले, $4.62 मॉडेल वापरात. त्यापैकी एक blocker आहे: सर्वात मोठ्या टेक्स्ट साइझवर स्वीडिशमधल्या iPhone SE वर तुम्ही text message पाठवूच शकत नाही.

<details>
<summary>तीन रन: LocalSend, AnkiDroid, Flutter चा animations नमुना</summary>

| ॲप | फोन | एजंटना काय सापडले | वेळ, मॉडेल वापर |
|---|---|---|---|
| [LocalSend](https://github.com/localsend/localsend) (Flutter, 100k stars) | 20: 10 Android, 10 iOS, 14 भाषा | 46 वेगवेगळे बग, 1 blocker: सर्वात मोठ्या टेक्स्ट साइझवर स्वीडिशमधल्या iPhone SE वर तुम्ही text message पाठवूच शकत नाही | 69 मिनिटे, $4.62 |
| [AnkiDroid](https://github.com/ankidroid/Anki-Android) (Kotlin, 12k stars, release APK) | 10 Android | 43 वेगवेगळे issues, त्यात 200% font वर अर्धी कापलेली उत्तराची बटणे आणि तीन भाषांमध्ये इंग्रजीतच राहिलेले "Get started" | 10 मिनिटांपेक्षा कमी, $4.69 |
| [Flutter चा animations नमुना](https://github.com/flutter/packages/tree/main/packages/animations/example) | 1 Android, 1 iOS | दोन्ही एजंटनी स्वतंत्रपणे नोंदवलेली तीच टायपिंगची चूक, आणि dark mode कडे दुर्लक्ष करणारे ॲप | 19 मिनिटे, $0.47 |

</details>

LocalSend च्या 46 पैकी 34 बगचा टेक्स्ट साइझ किंवा accessibility शी काहीही संबंध नव्हता: तुटलेले flows, गुपचूप होणारे failures, न झालेली भाषांतरे, टॅबलेटवरील layouts. स्क्रीनशॉट, प्रत्येक निष्कर्ष आणि ते पुन्हा चालवण्याचे commands: [docs/examples.md](docs/examples.md).

**तुमचे स्वतःचे ॲप टेस्ट केले?** [ते या यादीत जोडा](https://github.com/pierridotite/mobile-agent-testers/issues/new?template=show-your-app.yml): ॲप, फोन, एजंटना काय सापडले, आणि एक सार्वजनिक लिंक (तुमचा रन, किंवा ॲपच्या repository मध्ये तुम्ही उघडलेला issue). upstream ला बग कळवलेले ॲप्स आधी येतात. यादीत आल्यानंतर, [बॅज](../../docs/share.md#the-badge) तुमच्या README मध्ये लावा.

## योगदान

[Issues घेण्यासाठी तयार आहेत](https://github.com/pierridotite/mobile-agent-testers/issues/9), त्यापैकी काही [good first issues](https://github.com/pierridotite/mobile-agent-testers/labels/good%20first%20issue): नवीन personas, दुसरे agent CLI, GitLab CI, भाषांतरे. तुम्ही घेतलेल्या issue वर comment करा म्हणजे दोन लोक एकच गोष्ट बनवणार नाहीत. प्रत्येक काम कुठून सुरू होते आणि ते offline कसे टेस्ट करायचे हे [CONTRIBUTING.md](../../CONTRIBUTING.md) मध्ये आहे. pull request merge झाला, किंवा तुमच्या ॲपवर चालवले? [तुमचे काम दाखवा](../../docs/share.md).

## टीम्ससाठी hosted version (विचार सुरू आहे)

इथला workflow मोफत, open source आणि पूर्ण राहील. खाजगी ॲप्स असलेल्या टीम्ससाठी मी एका hosted version चा विचार करतो आहे: macOS runners समाविष्ट (खाजगी repo वर GitHub प्रत्येक macOS मिनिट दहापट मोजते) आणि product managers सह संपूर्ण टीमशी रिपोर्ट शेअर करण्यासाठी एक वेब डॅशबोर्ड.

याचा तुमच्या टीमला उपयोग होईल का? [तीन प्रश्नांची उत्तरे द्या](https://github.com/pierridotite/mobile-agent-testers/issues/new?template=teams.yml) किंवा [मला LinkedIn वर लिहा](https://www.linkedin.com/in/pierre-raffalli/). तुमच्या ॲपवर आधीच चालवले? [त्याला काय सापडले आणि काय आड आले ते सांगा](https://github.com/pierridotite/mobile-agent-testers/issues/new?template=usage-feedback.yml).

## Star history

<a href="https://star-history.com/#pierridotite/mobile-agent-testers&Date"><picture><source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=pierridotite/mobile-agent-testers&type=Date&theme=dark"><img src="https://api.star-history.com/svg?repos=pierridotite/mobile-agent-testers&type=Date" alt="Star History Chart"></picture></a>

## श्रेय

[Claude Code](https://docs.claude.com/en/docs/claude-code) ·
[AXe](https://github.com/cameroncooke/axe) ·
[android-emulator-runner](https://github.com/ReactiveCircus/android-emulator-runner)

## योगदानकर्ते

योगदान दिलेल्या सर्वांचे आभार. मदत करायची आहे? [इथून सुरुवात करा](../../CONTRIBUTING.md).

<a href="https://github.com/pierridotite/mobile-agent-testers/graphs/contributors"><img src="https://contrib.rocks/image?repo=pierridotite/mobile-agent-testers" alt="योगदानकर्ते" /></a>

Pierre Raffalli यांनी बनवले · [LinkedIn](https://www.linkedin.com/in/pierre-raffalli/) · [GitHub](https://github.com/pierridotite) · MIT license
