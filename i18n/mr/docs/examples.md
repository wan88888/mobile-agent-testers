# प्रत्यक्ष उदाहरणे

[English](../../../docs/examples.md) · [简体中文](../../zh-CN/docs/examples.md) · [日本語](../../ja/docs/examples.md) · [Español](../../es/docs/examples.md) · [Português](../../pt-BR/docs/examples.md) · [Tiếng Việt](../../vi/docs/examples.md) · [Türkçe](../../tr/docs/examples.md) · [Deutsch](../../de/docs/examples.md) · [हिन्दी](../../hi/docs/examples.md) · [한국어](../../ko/docs/examples.md) · [العربية](../../ar/docs/examples.md) · [Русский](../../ru/docs/examples.md) · [Bahasa Indonesia](../../id/docs/examples.md) · [Italiano](../../it/docs/examples.md) · [Svenska](../../sv/docs/examples.md) · [Polski](../../pl/docs/examples.md) · [Shqip](../../sq/docs/examples.md) · [繁體中文](../../zh-TW/docs/examples.md) · मराठी · [ไทย](../../th/docs/examples.md)

open-source ॲप्सवरील खरे रन, ज्यात काहीही मुद्दाम ठेवलेले नाही. प्रत्येक आकडा [रनमधून](../../../docs/runs/) आलेला आहे, जिथे प्रत्येक रिपोर्ट डिव्हाइसनुसार दिलेला आहे.

## फक्त accessibility नाही

मोठ्या टेक्स्टचे स्क्रीनशॉट सर्वात लक्षवेधी असतात, पण एजंट जे नोंदवतात त्याचा तो छोटासा भाग आहे. प्रत्येक persona चे एक ध्येय असते ("इंग्रजीशिवाय एक काम पूर्ण करा", "प्रत्येक text field तुर्की अक्षरे, emoji आणि खूप लांब टेक्स्टने भरा", "मध्येच ॲप सोडा, मग परत या") आणि तो ते नवीन वापरकर्त्यासारखे गाठायचा प्रयत्न करतो, म्हणून एजंट जे काही आड येते ते नोंदवतात:

- **तुटलेले flows आणि गुपचूप होणारे failures**: कायम loading होत राहणारी आणि काहीच सापडले नाही असे कधीच न सांगणारी डिव्हाइसची यादी (20 पैकी 12 फोन), फक्त "Error" सांगणारे अयशस्वी send, एखादा पत्ता उत्तर देत नसताना कायम वाट पाहत राहणारा dialog, चुकून एक टॅप झाल्यावर तुम्ही टाइप केलेले टाकून देणारा text dialog.
- **Onboarding आणि परवानग्या**: AnkiDroid तुम्ही एका system page वर all-files access देईपर्यंत setup अडवून ठेवते, कोणतेही स्पष्टीकरण न देता (त्याच्या 10 पैकी 8 एजंट).
- **भाषांतरे**: पोर्तुगीज, स्पॅनिश आणि जपानी फोनवर इंग्रजीतच राहिलेले "Get started", पोर्तुगीजमध्ये "Jogo da velha" (फुली-गोळा) असे नाव दिलेला # टॅब, अरबीमध्ये "B 14" असे लिहिलेले आकार, फोनच्या format ऐवजी ISO तारखा, फक्त इंग्रजीत असलेली privacy policy.
- **मजकूर**: Flutter च्या अधिकृत नमुन्यात टायपिंगची चूक, "Files: 1" असा मोजलेला text message, home screen वर कोणत्याही स्पष्टीकरणाशिवाय "#16 #15".
- **डिव्हाइस**: अरुंद column मध्ये फोनचा layout दाखवणारे टॅबलेट, Cancel आणि Confirm वर येणारा keyboard, यादीतील शेवटच्या items वर येणारा Android navigation bar, dark mode कडे दुर्लक्ष करणारे ॲप.
- **Data**: relaunch नंतर काहीच न राहणे (डेमो ॲपमध्ये).

LocalSend वर, 46 पैकी 34 बगचा टेक्स्ट साइझ किंवा accessibility शी काहीही संबंध नव्हता. प्रत्येक रिपोर्टच्या शेवटी persona चे मत आणि 10 पैकी गुण असतात (ते ॲप ठेवतील का?), म्हणून रनमधून फक्त काय तुटले आहे एवढेच नव्हे, तर नवीन वापरकर्ते कुठे गोंधळतात हेही दिसते.

## LocalSend: 20 एजंट, 20 डिव्हाइस, 14 भाषा

<p align="center"><img src="../../../assets/real-findings-localsend-20.png" alt="Flutter च्या overflow पट्ट्या असलेल्या LocalSend च्या चार स्क्रीन, प्रत्येक लाल चौकटीत: 200% टेक्स्टवरचा Pixel 7 जिथे सहाही Send बटणे overflow होतात, सर्वात मोठ्या टेक्स्ट साइझवर स्वीडिशमधला iPhone SE जिथे message dialog 149 pixels ने overflow होऊन text field आणि Confirm लपवतो, जर्मनमधला iPad Air जिथे Add बटण त्याच्या कार्डच्या 114 pixels बाहेर जाते, आणि डिफॉल्ट टेक्स्ट साइझवर फ्रेंचमधला iPhone SE जिथे एक row 28 pixels ने overflow होते" width="100%"></p>

[LocalSend](https://github.com/localsend/localsend) हे 100k stars असलेले Flutter ॲप आहे. एजंटना काय सापडले:

- iOS च्या सर्वात मोठ्या टेक्स्ट साइझवर स्वीडिशमधला iPhone SE: message dialog 149 px ने overflow होतो, त्यामुळे text field आणि Confirm स्क्रीनबाहेर जातात आणि तुम्ही टेक्स्ट पाठवूच शकत नाही.
- Android च्या 200% font वरचा Pixel 7: सहाही Send बटणे overflow होतात आणि त्यांची labels अर्धी कापली जातात. पहिल्या accessibility साइझवर इटालियनमधल्या iPhone 16 Plus वरही तसेच.
- मोठ्या टेक्स्टसह जर्मनमधला iPad Air: "Hinzufügen" त्याच्या कार्डच्या 114 px बाहेर जाते, आणि Settings मधील values शब्दाच्या मध्येच तुटतात.
- डिफॉल्ट टेक्स्ट साइझवर फ्रेंचमधला iPhone SE: "Recevoir via un lien" 28 px ने overflow होऊन एक checkbox लपवते.
- स्पॅनिशमधला Pixel Tablet: keyboard पत्त्याच्या dialog मधील Cancel आणि Confirm झाकतो.
- हाताने केलेले send अयशस्वी झाल्यावर फक्त "Error", "Erreur", "Fehler", "エラー", "Hata" किंवा "Erro" दिसते, कोणतेही कारण न देता. iOS वर, उत्तर न देणाऱ्या पत्त्यामुळे dialog कोणतीही प्रगती न दाखवता वाट पाहत राहतो (तीन एजंट).

एकूण 103 रिपोर्ट (1 blocker, 15 major). हाताने गट केल्यावर ते 46 वेगवेगळे बग आहेत, आणि त्यातले बहुतेक फक्त एकाच फोनने पाहिले:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/bugs-per-phone-dark.svg">
  <img src="../../../assets/bugs-per-phone-light.svg" alt="LocalSend च्या 46 पैकी 29 बग फक्त एकाच फोनने पाहिले, एकमेव blocker धरून. 6 बग 2 फोनने पाहिले, 6 बग 3 फोनने, आणि 4, 5, 6, 10 आणि 12 फोनने प्रत्येकी एक: मोठ्या टेक्स्टवर overflow होणारी send बटणे, accessibility label नसलेली icon बटणे, फक्त Error सांगणारे अयशस्वी send, शब्दाच्या मध्येच कापलेल्या settings values, आणि कायम loading होत राहणारी डिव्हाइसची यादी. कोणताही बग 20 पैकी 12 पेक्षा जास्त फोनने पाहिला नाही." width="100%">
</picture>

सुरुवातीपासून शेवटच्या रिपोर्टपर्यंत 69 मिनिटे (Free plan एका वेळी 5 macOS jobs चालवतो), 20 जणांसाठी $4.62 मॉडेल वापर. प्रत्येक रिपोर्ट, डिव्हाइसनुसार: [docs/runs/localsend-20.md](../../../docs/runs/localsend-20.md). स्वतः चालवून पाहा:

```bash
gh workflow run agent-testers.yml -f source_repo=localsend/localsend -f app_dir=app \
  -f app_id=org.localsend.localsend_app -f android_personas=all -f ios_personas=all -f record_video=true
```

## AnkiDroid: 10 एजंट, थेट release APK वरून

<p align="center"><img src="../../../assets/real-findings-ankidroid.png" alt="AnkiDroid च्या चार स्क्रीन, प्रत्येक अडचण लाल चौकटीत: 200% टेक्स्टवरचा Pixel 7 जिथे Again, Hard, Good आणि Easy बटणे अर्धी कापली आहेत (मोठी करून दाखवलेली), त्याच फोनचे Statistics पान जिथे ओळी उजव्या कडेबाहेर जातात, आणि पोर्तुगीज व जपानीमधली welcome screen जिथे Get started बटण अजूनही इंग्रजीत आहे" width="100%"></p>

[AnkiDroid](https://github.com/ankidroid/Anki-Android) हे 12k stars असलेले Kotlin ॲप आहे. 10 Android emulators वर 10 एजंट, त्यांच्या GitHub release च्या APK वरून, build न करता:

- Android च्या 200% font वरचा Pixel 7: Again / Hard / Good / Easy बटणे अर्धी कापली जातात, आणि Statistics चा टेक्स्ट उजव्या कडेबाहेर जातो. दुसऱ्या एजंटला त्यांच्या 2.26 alpha वरही बटणे कापलेलीच सापडली, "Show large answer buttons" चालू असताना दोन्ही rows मध्ये.
- पोर्तुगीज, स्पॅनिश आणि जपानीवर सेट केलेल्या डिव्हाइसवर welcome screen इंग्रजीत "Get started" म्हणते, तर बाकीची स्क्रीन भाषांतरित असते (तीन एजंट, प्रत्येकाने स्वतंत्रपणे).

83 रिपोर्ट, ज्यांचे गट केल्यावर 43 वेगवेगळे issues होतात (त्यापैकी दोन ॲपमुळे नव्हे, तर Android 10 आणि 11 च्या emulator images मधील जुन्या system WebView मुळे आहेत). सुरुवातीपासून शेवटच्या रिपोर्टपर्यंत 10 मिनिटांपेक्षा कमी, 10 जणांसाठी $4.69 मॉडेल वापर. प्रत्येक रिपोर्ट: [docs/runs/ankidroid-10.md](../../../docs/runs/ankidroid-10.md). स्वतः चालवून पाहा:

```bash
gh workflow run agent-testers.yml -f app_dir=. -f app_id=com.ichi2.anki -f brief=briefs/ankidroid.md \
  -f android_build="curl -fsSL -o anki.apk https://github.com/ankidroid/Anki-Android/releases/download/v2.25.3/AnkiDroid-2.25.3-full-universal.apk" \
  -f apk_path=anki.apk -f android_personas=all -f ios_personas=none -f block_hosts="ankiweb.net www.google-analytics.com"
```

## Flutter चा अधिकृत animations नमुना

<p align="center"><img src="../../../assets/real-finding-flutter.png" alt="Flutter च्या animations example ॲपच्या एकाच स्क्रीनवरचे दोन फोन, एक Pixel 7 आणि फ्रेंचमधला एक iPhone SE, Streamling your courses या शीर्षकाभोवती वर्तुळ: दोन्ही एजंटनी ही टायपिंगची चूक स्वतंत्रपणे नोंदवली" width="100%"></p>

[flutter/packages च्या example ॲपमध्ये](https://github.com/flutter/packages/tree/main/packages/animations/example), Pixel 7 वरच्या एका एजंटने आणि फ्रेंचमधल्या iPhone SE वरच्या दुसऱ्या एजंटने प्रत्येकी तीच टायपिंगची चूक नोंदवली, "Streamling your courses" ([ओळ 110](https://github.com/flutter/packages/blob/main/packages/animations/example/lib/shared_axis_transition.dart#L110)), आणि Android वरच्या एजंटच्या लक्षात आले की ॲप dark mode कडे दुर्लक्ष करते. 19 मिनिटे, $0.47 मॉडेल वापर.

तुमच्या ॲपवर चालवले? [त्याला काय सापडले ते शेअर करा](https://github.com/pierridotite/mobile-agent-testers/issues/new?title=Finding:%20) आणि ते [रनमध्ये](../../../docs/runs/) जोडले जाईल. तुम्ही यापैकी एखादे ॲप सांभाळत असाल आणि एखादा निष्कर्ष चुकीचा वाटत असेल, तर issue उघडा, तो दुरुस्त करून पुन्हा चालवला जाईल.
