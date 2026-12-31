# वारंवार विचारले जाणारे प्रश्न

[English](../../../docs/faq.md) · [简体中文](../../zh-CN/docs/faq.md) · [日本語](../../ja/docs/faq.md) · [Español](../../es/docs/faq.md) · [Português](../../pt-BR/docs/faq.md) · [Tiếng Việt](../../vi/docs/faq.md) · [Türkçe](../../tr/docs/faq.md) · [Deutsch](../../de/docs/faq.md) · [हिन्दी](../../hi/docs/faq.md) · [한국어](../../ko/docs/faq.md) · [العربية](../../ar/docs/faq.md) · [Русский](../../ru/docs/faq.md) · [Bahasa Indonesia](../../id/docs/faq.md) · [Italiano](../../it/docs/faq.md) · [Svenska](../../sv/docs/faq.md) · [Polski](../../pl/docs/faq.md) · [Shqip](../../sq/docs/faq.md) · [繁體中文](../../zh-TW/docs/faq.md) · मराठी · [ไทย](../../th/docs/faq.md)

## 20 एजंटना फक्त तोच बग 20 वेळा सापडतो का?

नाही. LocalSend वर, 103 रिपोर्ट म्हणजे 46 वेगवेगळे बग होते, आणि त्यापैकी 29 फक्त एकाच एजंटला सापडले, blocker धरून ([चार्ट](examples.md#localsend-20-एजंट-20-डिव्हाइस-14-भाषा)). उजवीकडून डावीकडे लिहिण्याचे बग फक्त दोन अरबी personas कडून आले, आणि टॅबलेटचे बग चार टॅबलेटकडून. पुन्हा पुन्हा आलेले बग म्हणजे संपूर्ण ॲपमध्ये सगळ्यांनाच दिसणाऱ्या स्थिती होत्या, जसे डिव्हाइसची रिकामी यादी.

## याचा खर्च किती येतो?

सार्वजनिक repos साठी GitHub चे runners मोफत आहेत, macOS सुद्धा. [या रनमध्ये](../../../docs/runs/) मॉडेल वापर प्रत्येक एजंटसाठी $0.15 ते $0.55 होता, म्हणजे 20 फोनसाठी सुमारे $5. Claude subscription असल्यास, रन बिलाऐवजी तुमच्या plan च्या वापरातून मोजले जातात. कमी खर्चासाठी, `model=haiku` किंवा दुसऱ्या provider चे मॉडेल वापरा: [docs/cheaper-models.md](../../../docs/cheaper-models.md).

## एका रनला किती वेळ लागतो?

प्रत्येक एजंट 1 ते 18 मिनिटे फिरून पाहतो. AnkiDroid च्या 10 Android एजंटना सुरुवातीपासून शेवटच्या रिपोर्टपर्यंत 10 मिनिटांपेक्षा कमी लागली. LocalSend च्या 20 डिव्हाइसना builds धरून 69 मिनिटे लागली, कारण Free plan एका वेळी 5 macOS jobs चालवतो.

## मला Mac लागेल का?

नाही. सगळे काही GitHub च्या runners वर चालते: Android साठी Linux, iOS साठी macOS. तुम्हाला `gh` CLI आणि Claude subscription किंवा API key लागते, आणि बाकीचे `./setup.sh` (Windows वर `.\setup.ps1`) करते.

## दोन रन तोच निकाल देतील का?

नाही. प्रत्येक एजंट फिरून पाहतो, त्यामुळे दोन रन कधीच एकाच मार्गाने जात नाहीत: त्याच प्रकारचे बग अपेक्षित ठेवा, तीच यादी नाही. regressions साठी scripted टेस्ट (Maestro, Appium) ठेवा, पाहा [तुलना कशी आहे](../../../docs/compare.md).

## माझे रिपोर्ट सार्वजनिक असतात का?

नाही. सार्वजनिक repo चे logs सार्वजनिक असतात, म्हणून रिपोर्ट, स्क्रीनशॉट आणि व्हिडिओ runner सोडण्यापूर्वी तुमच्या key ने encrypt केले जातात, आणि फक्त तुम्हीच ते decrypt करू शकता. Analytics hosts फोनच्या आतच बंद केले जातात. test accounts वापरा, खरी accounts कधीही नाहीत. अधिक माहिती [PRIVACY.md](../../../PRIVACY.md) मध्ये.

## मी closed-source ॲप टेस्ट करू शकतो का?

हो. workflow एका खाजगी repo मधून चालवा, तुमच्या ॲपच्या repo साठी फक्त वाचता येणाऱ्या `SOURCE_REPO_TOKEN` सह, किंवा `android_build` आणि `ios_build` आधीच build झालेल्या APK किंवा .app कडे वळवा. खाजगी repos तुमची Actions मिनिटे वापरतात, आणि macOS ची मिनिटे दहापट मोजली जातात.

## मी माझे स्वतःचे personas बनवू शकतो का?

हो. persona म्हणजे [personas.json](../../../personas.json) मधील काही ओळी: डिव्हाइस, OS version, भाषा, टेक्स्ट साइझ, dark mode, ठिकाण, ते कोण आहेत आणि ते काय करायचा प्रयत्न करतात. `device` मधील पर्यायी settings: `"increase_contrast": true` (iOS वर Increase Contrast, Android वर high contrast text), `"reduce_motion": true` (iOS आणि वेब: Android emulators आधीच animations बंद ठेवून चालतात), `"color_filter"` (`"protanopia"`, `"deuteranopia"` किंवा `"tritanopia"`, Android, iOS आणि वेबवर स्क्रीनशॉटला लावला जातो) आणि `"network"` (`"slow"` किंवा `"flaky"`, फक्त Android emulator).

## यात काय चुकते?

कधी कधी ते स्क्रीन चुकीची वाचते: LocalSend च्या 20 पैकी 3 एजंटनी Simulator च्या इंग्रजी keyboard ला ॲपचा भाग समजून नोंदवले. प्रत्येक एजंटची काही मिनिटे मुख्य मार्ग तपासतात, मोठ्या ॲपचा प्रत्येक कोपरा नाही. प्रत्येक निष्कर्षासोबत क्रमांक दिलेले स्क्रीनशॉट असतात, म्हणून काहीही file करण्यापूर्वी ते तपासा.

## मर्यादा

- सार्वजनिक repos साठी GitHub runners मोफत आहेत: एका वेळी सुमारे 20 jobs, macOS वर 5.
- 5 तासांची वापर मर्यादा असलेल्या plans वर, 20 एजंट ती ~15 मिनिटांत संपवू शकतात: 6-10 च्या batches मध्ये चालवा.
- Hosted runners repo च्या स्वतःच्या project साठी असतात. closed-source ॲपसाठी, workflow तुमच्या खाजगी repo मध्ये किंवा तुमच्या स्वतःच्या Mac वर चालवा.

## हे कसे चालते

<p align="center"><img src="../../../assets/how-it-works.svg" alt="हे कसे चालते: एक workflow ॲप build करतो, मग प्रत्येक persona साठी एक emulator किंवा simulator आणि एक एजंट, encrypt केलेले रिपोर्ट, तुमच्या मशीनवर सारांश" width="100%"></p>

- **Personas** डिव्हाइस ठरवतात: मॉडेल, OS, font साइझ, dark mode, भाषा, ठिकाण.
- **प्रत्येक एजंटला तीन tools**: स्क्रीन पाहणे (टॅपच्या coordinates सह), gestures, टायपिंग.
- **प्रत्येक स्क्रीनवर accessibility check**: नाव नसलेले controls आणि 48 dp (Android) किंवा 44 pt (iOS) पेक्षा लहान touch targets, जे एजंटने स्क्रीनशॉटवर खात्री करायचे असतात.
- **Encrypt केलेले निकाल**: सार्वजनिक repo चे logs सार्वजनिक असतात, म्हणून सगळे काही तुमच्या key ने encrypt केले जाते.
- **Analytics बंद** फोनच्या आतच, त्यामुळे टेस्ट तुमच्या खऱ्या आकडेवारीला कधीच हात लावत नाहीत.
- **एक सारांश** तुमच्या मशीनवर. एकच गोष्ट सांगणारे रिपोर्ट मॉडेलशिवाय एकत्र केले जातात, आणि प्रत्येक issue त्याला कशाचा आधार आहे ते दाखवतो ([docs/triage.md](../../../docs/triage.md)). `SUMMARY_GROUPING=1` दिल्यास, Claude एकाच बगचे वर्णन करणारे रिपोर्ट एकत्र करतो (तुमच्या Claude login वर एक call), त्यामुळे प्रत्येक बग किती personas ना दिसला आणि कोणत्या personas ना कोणत्या प्रकारचे issue सापडले हे तुम्हाला दिसते. `SUMMARY_WEBHOOK_URL` सेट केल्यास, एक छोटी आवृत्ती तुमच्या Slack किंवा Discord webhook लाही जाते, फक्त तुमच्या मशीनवरून.
- **Draft issues** तुमच्या मशीनवर: `python3 scripts/draft_issues.py runs/<id>` `SUMMARY.md` मधून प्रत्येक निष्कर्षासाठी एका GitHub issue ची झलक दाखवते, आणि `--create --repo OWNER/REPO` तुम्ही खात्री केलेले issues `gh` ने उघडते.
- **टेस्ट** प्रत्येक push वर, offline आणि फोनशिवाय: accessibility check, persona matrix, सारांश, encrypt केलेले निकाल ([tests/](../../../tests/)).

## Maestro, Appium किंवा agent-device का नाही?

ते तुम्ही लिहिलेल्या टेस्ट चालवतात. हे एजंट कोणी टेस्ट करायचा विचारही केला नाही ते शोधतात.

| | mobile-agent-testers | Maestro, Appium, Detox, e2e |
|---|---|---|
| तुम्ही लिहिता | काहीच नाही: यादीतून personas निवडा | Flows किंवा test code |
| हे पकडते | तुटलेले flows, गुपचूप होणाऱ्या चुका, न झालेली भाषांतरे, मोठ्या टेक्स्टवरचा layout, dark mode, गोंधळात टाकणारा मजकूर | प्रत्येक टेस्ट जे तपासते ते |
| प्रत्येक रनमध्ये तोच निकाल | नाही: प्रत्येक रन फिरून पाहतो, म्हणून स्क्रीनशॉट तपासा | हो |

[agent-device](https://github.com/callstackincubator/agent-device) एका coding एजंटला एका simulator वर हात देते. हे संपूर्ण session चालवते: ते ॲप build करते, प्रत्येक persona ला त्याचे स्वतःचे डिव्हाइस देते आणि encrypt केलेले रिपोर्ट गोळा करते. release आधी एजंट वापरा, आणि regressions साठी scripted flows.

Firebase Test Lab Robo, mobile-mcp, phonedriver आणि मानवी beta testers सह संपूर्ण तुलना: [docs/compare.md](../../../docs/compare.md).
