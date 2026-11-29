import re
from typing import Optional
from sqlalchemy.orm import Session
from app.models import Product, ProductAlias
from app.services.multilingual_data import BOUNDARY_CHARS

# Registered languages: all 13 Indian languages now active end-to-end.
# Add aliases for new languages in MULTILINGUAL_ALIASES below without touching transaction logic.
REGISTERED_LANGUAGES: dict[str, dict[str, str]] = {
    "en": {"label": "English (India)", "native": "English", "status": "active"},
    "hi": {"label": "Hindi", "native": "हिन्दी", "status": "active"},
    "hing": {"label": "Hinglish", "native": "Hinglish", "status": "active"},
    "bn": {"label": "Bengali", "native": "বাংলা", "status": "active"},
    "ta": {"label": "Tamil", "native": "தமிழ்", "status": "active"},
    "te": {"label": "Telugu", "native": "తెలుగు", "status": "active"},
    "mr": {"label": "Marathi", "native": "मराठी", "status": "active"},
    "gu": {"label": "Gujarati", "native": "ગુજરાતી", "status": "active"},
    "pa": {"label": "Punjabi", "native": "ਪੰਜਾਬੀ", "status": "active"},
    "kn": {"label": "Kannada", "native": "ಕನ್ನಡ", "status": "active"},
    "ml": {"label": "Malayalam", "native": "മലയാളം", "status": "active"},
    "or": {"label": "Odia", "native": "ଓଡ଼ିଆ", "status": "active"},
    "bho": {"label": "Bhojpuri", "native": "भोजपुरी", "status": "active"},
}

# Canonical product name -> language code -> aliases (including common STT & spoken variants).
# Products, SaleItems, and stock remain stored canonically and language-independently.
MULTILINGUAL_ALIASES: dict[str, dict[str, list[str]]] = {
    "Sugar": {
        "en": ["sugar"],
        "hi": ["चीनी", "शक्कर", "शुगर", "चिनी", "चिनि", "सीनी", "शकर"],
        "hing": ["cheeni", "chini", "shakkar", "shakar", "cini", "genie", "sugar"],
        "bn": ["চিনি", "চিনির", "শর্করা"],
        "ta": ["சர்க்கரை", "சீனி", "சக்கரை", "சுகர்"],
        "te": ["చక్కెర", "పంచదార", "షుగర్"],
        "mr": ["साखर", "साखरेची", "शुगर"],
        "gu": ["ખાંડ", "સાકર", "શુગર"],
        "pa": ["ਖੰਡ", "ਚੀਨੀ", "ਸ਼ੱਕਰ"],
        "kn": ["ಸಕ್ಕರೆ", "ಶುಗರ್"],
        "ml": ["പഞ്ചസാര", "ഷുഗർ"],
        "or": ["ଚିନି", "ଶର୍କରା"],
        "bho": ["चीनी", "शक्कर"],
    },
    "Rice": {
        "en": ["rice"],
        "hi": ["चावल", "चावला", "चावुल", "राइस"],
        "hing": ["chawal", "chaawal", "chaval", "chabal", "rice"],
        "bn": ["চাল", "চালের", "রাইস"],
        "ta": ["அரிசி", "ரைஸ்"],
        "te": ["బియ్యం", "రైస్"],
        "mr": ["तांदूळ", "तांदुळ", "भात"],
        "gu": ["ચોખા", "રાઈસ"],
        "pa": ["ਚੌਲ", "ਚਾਵਲ"],
        "kn": ["ಅಕ್ಕಿ", "ರೈಸ್"],
        "ml": ["അരി", "റൈസ്"],
        "or": ["ଚାଉଳ", "ଚାଉଲ"],
        "bho": ["चाउर", "चावल"],
    },
    "Wheat Flour": {
        "en": ["wheat flour", "flour"],
        "hi": ["आटा", "गेहूं का आटा", "गेहूँ का आटा", "अटा", "आट्टा", "अट्टा", "आता", "फ्लोर"],
        "hing": ["aata", "atta", "ata", "gehun ka aata", "wheat flour"],
        "bn": ["আটা", "ময়দা", "গমের আটা"],
        "ta": ["கோதுமை மாவு", "ஆட்டா", "மாவு"],
        "te": ["గోధుమ పిండి", "ఆటా", "పిండి"],
        "mr": ["गव्हाचे पीठ", "पीठ", "कणिक", "आटा"],
        "gu": ["ઘઉંનો લોટ", "લોટ", "આટા"],
        "pa": ["ਆਟਾ", "ਕਣਕ ਦਾ ਆਟਾ"],
        "kn": ["ಗೋಧಿ ಹಿಟ್ಟು", "ಹಿಟ್ಟು", "ಆಟಾ"],
        "ml": ["ഗോതമ്പ് പൊടി", "ആട്ട", "മാവ്"],
        "or": ["ଅଟା", "ଗହମ ଅଟା"],
        "bho": ["आटा", "पिसान", "गेहूं के आटा"],
    },
    "Cooking Oil": {
        "en": ["cooking oil", "oil"],
        "hi": ["तेल", "सरसों का तेल", "कुकिंग ऑयल", "ऑयल", "ऑइल", "टेल", "रिफाइंड"],
        "hing": ["tel", "tail", "sarson ka tel", "refined oil", "oil"],
        "bn": ["তেল", "ভোজ্য তেল", "সরিষার তেল", "অয়েল"],
        "ta": ["சமையல் எண்ணெய்", "எண்ணெய்", "ஆயில்"],
        "te": ["వంట నూనె", "నూనె", "ఆయిల్"],
        "mr": ["स्वयंपाकाचे तेल", "तेल", "खाण्याचे तेल"],
        "gu": ["રાંધવાનું તેલ", "તેલ", "ઓઇਲ"],
        "pa": ["ਤੇਲ", "ਸਰ੍ਹੋਂ ਦਾ ਤੇਲ", "ਕੁਕਿੰਗ ਆਇਲ"],
        "kn": ["ಅಡುಗೆ ಎಣ್ಣೆ", "ಎಣ್ಣೆ", "ಆಯಿಲ್"],
        "ml": ["പാചക എണ്ണ", "എണ്ണ", "ഓയിൽ"],
        "or": ["ତେଲ", "ରୋଷେଇ ତେଲ", "ସୋରିଷ ତେଲ"],
        "bho": ["तेल", "सरसो के तेल"],
    },
    "Biscuits": {
        "en": ["biscuit", "biscuits"],
        "hi": ["बिस्कुट", "बिस्किट", "बिस्किट्स", "बिस्कुट्स", "बिस्कट", "पारले जी"],
        "hing": ["biskut", "biscuit", "biscuits", "parle g"],
        "bn": ["বিস্কুট", "বিস্কিট"],
        "ta": ["பிஸ்கட்", "பிஸ்கெட்"],
        "te": ["బిస్కెట్", "బిస్కెట్లు", "బిస్కట్"],
        "mr": ["बिस्किट", "बिस्किटे", "बिस्कुट"],
        "gu": ["બિસ્કિટ", "બિસ્કુટ"],
        "pa": ["ਬਿਸਕੁਟ", "ਬਿਸਕਿੱਟ"],
        "kn": ["ಬಿಸ್ಕೆಟ್", "ಬಿಸ್ಕತ್ತು"],
        "ml": ["ബിസ്കറ്റ്", "ബിസ്ക്കറ്റ്"],
        "or": ["ବିସ୍କୁଟ", "ବିସ୍କିଟ୍"],
        "bho": ["बिस्कुट", "बिस्किट"],
    },
    "Milk": {
        "en": ["milk"],
        "hi": ["दूध", "दुध", "मिल्क"],
        "hing": ["doodh", "dudh", "milk"],
        "bn": ["দুধ", "মিল্ক"],
        "ta": ["பால்", "மில்க்"],
        "te": ["పాలు", "మిల్క్"],
        "mr": ["दूध", "दुध"],
        "gu": ["દૂધ", "મિલ્ક"],
        "pa": ["ਦੁੱਧ", "ਮਿਲਕ"],
        "kn": ["ಹಾಲು", "ಮಿಲ್ಕ್"],
        "ml": ["പാൽ", "മിൽക്ക്"],
        "or": ["କ୍ଷୀର", "ଦୁଧ"],
        "bho": ["दूध", "दुध"],
    },
    "Tea": {
        "en": ["tea"],
        "hi": ["चाय", "चाय पत्ती", "चाए", "टी"],
        "hing": ["chai", "chay", "chai patti", "tea"],
        "bn": ["চা", "চাপাতা", "চায়ের পাতা"],
        "ta": ["தேநீர்", "டீ", "டீத்தூள்"],
        "te": ["టీ", "చాయ్", "టీ పొడి"],
        "mr": ["चहा", "चहा पावडर"],
        "gu": ["ચા", "ચાની પત્તી"],
        "pa": ["ਚਾਹ", "ਚਾਹ ਪੱਤੀ"],
        "kn": ["ಚಹಾ", "ಟೀ", "ಟೀ ಪುಡಿ"],
        "ml": ["ചായ", "ചായപ്പൊടി", "ടീ"],
        "or": ["ଚା", "ଚା ପତି", "ଚାହା"],
        "bho": ["चाय", "चाह", "चाय पत्ती"],
    },
    "Salt": {
        "en": ["salt"],
        "hi": ["नमक", "सॉल्ट"],
        "hing": ["namak", "nimak", "salt"],
        "bn": ["লবণ", "নুন"],
        "ta": ["உப்பு", "சால்ட்"],
        "te": ["ఉప్పు", "సాల్ట్"],
        "mr": ["मीठ"],
        "gu": ["મીઠું", "નિમક"],
        "pa": ["ਨਮਕ", "ਲੂਣ"],
        "kn": ["ಉಪ್ಪು"],
        "ml": ["ഉപ്പ്"],
        "or": ["ଲୁଣ"],
        "bho": ["नून", "नमक"],
    },
    "Dal": {
        "en": ["lentils", "dal"],
        "hi": ["दाल", "दालें"],
        "hing": ["daal", "dal"],
        "bn": ["ডাল", "মসুর ডাল"],
        "ta": ["பருப்பு", "துவரம் பருப்பு", "தால்"],
        "te": ["పప్పు", "కందిపప్పు"],
        "mr": ["डाळ", "तूर डाळ"],
        "gu": ["દાળ", "તુવેર દાળ"],
        "pa": ["ਦਾਲ", "ਦਾਲਾਂ"],
        "kn": ["ಬೇಳೆ", "ತೊಗರಿ ಬೇಳೆ"],
        "ml": ["പരിപ്പ്", "തുവരപ്പരിപ്പ്"],
        "or": ["ଡାଲି", "ହରଡ଼ ଡାଲି"],
        "bho": ["दाल", "दालि"],
    },
    "Soap": {
        "en": ["soap"],
        "hi": ["साबुन", "साबन", "सोप"],
        "hing": ["sabun", "saboon", "soap"],
        "bn": ["সাবান"],
        "ta": ["சோப்பு", "சோப்"],
        "te": ["సబ్బు", "సోప్"],
        "mr": ["साबण"],
        "gu": ["સાબુ", "સોપ"],
        "pa": ["ਸਾਬਣ"],
        "kn": ["ಸಾಬೂನು", "ಸೋಪ್"],
        "ml": ["സോപ്പ്"],
        "or": ["ସାବୁନ"],
        "bho": ["साबुन", "साबन"],
    },
    "Turmeric Powder": {
        "en": ["turmeric powder", "turmeric"],
        "hi": ["हल्दी", "हल्दी पाउडर"],
        "hing": ["haldi", "haldi powder"],
        "bn": ["হলুদ", "হলুদ গুঁড়ো"],
        "ta": ["மஞ்சள்", "மஞ்சள் தூள்"],
        "te": ["పసుపు"],
        "mr": ["हळद", "हळद पावडर"],
        "gu": ["હળદર"],
        "pa": ["ਹਲਦੀ", "ਹਲਦੀ ਪਾਊਡਰ"],
        "kn": ["ಅರಿಶಿನ", "ಅರಿಶಿನ ಪುಡಿ"],
        "ml": ["മഞ്ഞൾ", "മഞ്ഞൾപ്പൊടി"],
        "or": ["ହଳଦୀ", "ହଳଦୀ ଗୁଣ୍ଡ"],
        "bho": ["हरदी", "हल्दी"],
    },
    "Chilli Powder": {
        "en": ["chilli powder", "chili powder", "red chilli"],
        "hi": ["लाल मिर्च", "मिर्च", "मिर्च पाउडर"],
        "hing": ["mirchi", "lal mirch", "mirch powder"],
        "bn": ["লঙ্কা গুঁড়ো", "মরিচ গুঁড়ো", "লাল মরিচ"],
        "ta": ["மிளகாய் தூள்", "மிளகாய்"],
        "te": ["కారం", "మిర్చి పొడి"],
        "mr": ["मिरची पावडर", "तिखट", "लाल तिखट"],
        "gu": ["મરચું", "લાલ મરચું", "મરચાની ભૂકી"],
        "pa": ["ਲਾਲ ਮਿਰਚ", "ਮਿਰਚ ਪਾਊਡਰ"],
        "kn": ["ಮೆಣಸಿನ ಪುಡಿ", "ಖಾರದ ಪುಡಿ"],
        "ml": ["മുളകുപൊടി", "മുളക്"],
        "or": ["ଲଙ୍କା ଗୁଣ୍ଡ", "ନାଲି ଲଙ୍କା"],
        "bho": ["मिर्चा", "मिरचाई", "लाल मिर्च"],
    },
    "Cumin Seeds": {
        "en": ["cumin seeds", "cumin"],
        "hi": ["जीरा", "जीरा साबुत"],
        "hing": ["jeera", "zira"],
        "bn": ["জিরা", "জিরে"],
        "ta": ["சீரகம்"],
        "te": ["జీలకర్ర"],
        "mr": ["जिरे", "जीरे"],
        "gu": ["જીરું", "જીરુ"],
        "pa": ["ਜੀਰਾ"],
        "kn": ["ಜೀರಿಗೆ"],
        "ml": ["ജീരകം"],
        "or": ["ଜିରା"],
        "bho": ["जीरा"],
    },
    "Ghee": {
        "en": ["ghee", "clarified butter"],
        "hi": ["घी", "देसी घी"],
        "hing": ["desi ghee", "ghee"],
        "bn": ["ঘি", "গাওয়া ঘি"],
        "ta": ["நெய்"],
        "te": ["నెయ్యి"],
        "mr": ["तूप", "साजूक तूप"],
        "gu": ["ઘી", "દેશી ઘી"],
        "pa": ["ਘਿਓ", "ਦੇਸੀ ਘਿਓ"],
        "kn": ["ತುಪ್ಪ"],
        "ml": ["നെയ്യ്"],
        "or": ["ଘିଅ"],
        "bho": ["घीव", "घी"],
    },
    "Butter": {
        "en": ["butter"],
        "hi": ["मक्खन", "बटर"],
        "hing": ["makkhan", "amul butter", "butter"],
        "bn": ["মাখন", "বাটার"],
        "ta": ["வெண்ணெய்", "பட்டர்"],
        "te": ["వెన్న", "బటర్"],
        "mr": ["लोणी", "बटर"],
        "gu": ["માખણ", "બટર"],
        "pa": ["ਮੱਖਣ", "ਬਟਰ"],
        "kn": ["ಬೆಣ್ಣೆ", "ಬಟರ್"],
        "ml": ["വെണ്ണ", "ബട്ടർ"],
        "or": ["ଲହୁଣୀ", "ବଟର"],
        "bho": ["मक्खन", "नेनुआ"],
    },
    "Namkeen": {
        "en": ["namkeen", "savory snacks"],
        "hi": ["नमकीन", "भुजिया", "मिक्सचर"],
        "hing": ["bhujia", "mixture", "namkeen"],
        "bn": ["চানাচুর", "নমকিন", "ভুজিয়া"],
        "ta": ["மிக்சர்", "நம்கீன்"],
        "te": ["మిక్చర్", "నమ్కీన్"],
        "mr": ["फरसाण", "चिवडा", "नमकीन"],
        "gu": ["નમકીન", "ફરસાણ", "ચવાણું"],
        "pa": ["ਨਮਕੀਨ", "ਭੁਜੀਆ"],
        "kn": ["ಮಿಕ್ಸ್ಚರ್", "ಖಾರ", "ನಮ್ಕೀನ್"],
        "ml": ["മിക്സ്ചർ", "നമ്കീൻ"],
        "or": ["ମିକ୍ସଚର", "ନମକିନ"],
        "bho": ["नमकीन", "दालमोट", "भुजिया"],
    },
    "Potato Chips": {
        "en": ["potato chips", "wafers"],
        "hi": ["आलू चिप्स", "चिप्स"],
        "hing": ["aloo chips", "lays", "chips"],
        "bn": ["আলুর চিপস", "চিপস"],
        "ta": ["உருளைக்கிழங்கு சிப்ஸ்", "சிப்ஸ்"],
        "te": ["పొటాటో చిప్స్", "చిప్స్"],
        "mr": ["बटाटा वेफर्स", "चिप्स"],
        "gu": ["બટાકા વેફર્સ", "ચિપ્સ"],
        "pa": ["ਆਲੂ ਚਿਪਸ", "ਚਿਪਸ"],
        "kn": ["ಆಲೂಗಡ್ಡೆ ಚಿಪ್ಸ್", "ಚಿಪ್ಸ್"],
        "ml": ["പൊട്ടറ്റോ ചിപ്സ്", "ചിപ്സ്"],
        "or": ["ଆଳୁ ଚିପ୍ସ", "ଚିପ୍ସ"],
        "bho": ["आलू चिप्स", "चिप्स"],
    },
    "Coffee": {
        "en": ["coffee"],
        "hi": ["कॉफी", "कॉफ़ी"],
        "hing": ["kafi", "coffee"],
        "bn": ["কফি"],
        "ta": ["காபி", "காஃபி"],
        "te": ["కాఫీ"],
        "mr": ["कॉफी"],
        "gu": ["કોફી"],
        "pa": ["ਕਾਫੀ"],
        "kn": ["ಕಾಫಿ"],
        "ml": ["കോഫി", "കാപ്പി"],
        "or": ["କଫି"],
        "bho": ["कॉफी"],
    },
    "Cold Drink": {
        "en": ["cold drink", "soft drink", "soda"],
        "hi": ["कोल्ड ड्रिंक", "सॉफ्ट ड्रिंक"],
        "hing": ["pepsi", "coke", "thums up", "cold drink"],
        "bn": ["কোল্ড ড্রিঙ্ক", "সফট ড্রিঙ্ক"],
        "ta": ["குளிர்பானம்", "கோல்ட் டிரிங்க்"],
        "te": ["కూల్ డ్రింక్", "సాఫ్ట్ డ్రింక్"],
        "mr": ["कोल्ड ड्रिंक", "थंड पेय"],
        "gu": ["કોલ્ડ ડ્રિંક", "ઠંડુ પીણું"],
        "pa": ["ਕੋਲਡ ਡਰਿੰਕ", "ਠੰਡਾ"],
        "kn": ["ಕೋಲ್ಡ್ ಡ್ರಿಂಕ್", "ತಂಪು ಪಾನೀಯ"],
        "ml": ["കോൾഡ് ഡ്രിങ്ക്", "തണുത്ത പാനീയം"],
        "or": ["କୋଲ୍ଡ ଡ୍ରିଙ୍କ"],
        "bho": ["कोल्ड ड्रिंक", "ठंडा"],
    },
    "Hair Oil": {
        "en": ["hair oil", "coconut oil"],
        "hi": ["बालों का तेल", "नारियल तेल", "हेयर ऑयल"],
        "hing": ["nariyal tel", "parachute", "hair oil"],
        "bn": ["চুলের তেল", "নারকেল তেল"],
        "ta": ["தேங்காய் எண்ணெய்", "ஹேர் ஆயில்"],
        "te": ["కొబ్బరి నూనె", "హెయిర్ ఆయిల్"],
        "mr": ["केसांचे तेल", "खोबरेल तेल"],
        "gu": ["વાળનું તેલ", "કોપરેલ"],
        "pa": ["ਵਾਲਾਂ ਦਾ ਤੇਲ", "ਨਾਰੀਅਲ ਤੇਲ"],
        "kn": ["ಕೊಬ್ಬರಿ ಎಣ್ಣೆ", "ಹೇರ್ ಆಯಿಲ್"],
        "ml": ["വെളിച്ചെണ്ണ", "ഹെയർ ഓയിൽ"],
        "or": ["ନଡ଼ିଆ ତେଲ", "ଚୁଟି ତେଲ"],
        "bho": ["नारियल तेल", "कपार के तेल"],
    },
    "Shampoo": {
        "en": ["shampoo"],
        "hi": ["शैम्पू", "शैंपू"],
        "hing": ["shampu", "shampoo"],
        "bn": ["শ্যাম্পু"],
        "ta": ["ஷாம்பு"],
        "te": ["షాంపూ"],
        "mr": ["शॅम्पू", "शाम्पू"],
        "gu": ["શેમ્પૂ"],
        "pa": ["ਸ਼ੈਂਪੂ"],
        "kn": ["ಶಾಂಪೂ"],
        "ml": ["ഷാംപൂ"],
        "or": ["ସାମ୍ପୁ"],
        "bho": ["शैम्पू"],
    },
    "Detergent Powder": {
        "en": ["detergent powder", "detergent", "washing powder"],
        "hi": ["डिटर्जेंट", "वाशिंग पाउडर", "सर्फ", "कपड़े धोने का पाउडर"],
        "hing": ["surf", "surf excel", "detergent", "washing powder"],
        "bn": ["ডিটারজেন্ট", "ওয়াশিং পাউডার", "সার্ফ"],
        "ta": ["சலவை தூள்", "டிடர்ஜென்ட்", "சர்ப்"],
        "te": ["డిటర్జెంట్", "వాషింగ్ పౌడర్", "సర్ఫ్"],
        "mr": ["डिटर्जंट", "वॉशिंग पावडर", "निर्मा"],
        "gu": ["ડિટર્જન્ટ", "વોશિંગ પાવડર"],
        "pa": ["ਡਿਟਰਜੈਂਟ", "ਵਾਸ਼ਿੰਗ ਪਾਊਡਰ", "ਸਰਫ"],
        "kn": ["ಡಿಟರ್ಜೆಂಟ್", "ವಾಷಿಂಗ್ ಪೌಡರ್"],
        "ml": ["ഡിറ്റർജന്റ്", "വാഷിംഗ് പൗഡർ"],
        "or": ["ଡିଟରଜେଣ୍ଟ", "ସର୍ଫ"],
        "bho": ["सर्फ", "डिटर्जेंट"],
    },
    "Dishwash Bar": {
        "en": ["dishwash bar", "dishwash"],
        "hi": ["बर्तन साबुन", "डिशवॉश बार", "विम"],
        "hing": ["vim", "bartan sabun", "dishwash"],
        "bn": ["বাসন মাজার সাবান", "ডিশওয়াশ বার", "ভিম"],
        "ta": ["பாத்திரம் கழுவும் சோப்பு", "விம்"],
        "te": ["గిన్నెలు కడిగే సబ్బు", "డిష్‌వాష్"],
        "mr": ["भांडी घासायचा साबण", "डिशवॉश बार"],
        "gu": ["વાસણનો સાબુ", "ડિશવોશ"],
        "pa": ["ਭਾਂਡੇ ਧੋਣ ਵਾਲਾ ਸਾਬਣ", "ਡਿਸ਼ਵਾਸ਼"],
        "kn": ["ಪಾತ್ರೆ ತೊಳೆಯುವ ಸೋಪು", "ಡಿಶ್‌ವಾಶ್"],
        "ml": ["പാത്രം കഴുകുന്ന സോപ്പ്", "ഡിഷ്‌വാഷ്"],
        "or": ["ବାସନ ମାଜିବା ସାବୁନ"],
        "bho": ["बरतन के साबुन", "विम"],
    },
    "Notebook": {
        "en": ["notebook", "register"],
        "hi": ["नोटबुक", "कॉपी", "रजिस्टर"],
        "hing": ["copy", "notebook", "register"],
        "bn": ["খাতা", "নোটবুক"],
        "ta": ["நோட்டு", "நோட்புக்"],
        "te": ["నోట్‌బుక్", "పుస్తకం"],
        "mr": ["वही", "नोटबुक"],
        "gu": ["નોટબુક", "ચોપડો"],
        "pa": ["ਕਾਪੀ", "ਨੋਟਬੁੱਕ"],
        "kn": ["ನೋಟ್‌ಬುಕ್", "ಪುಸ್ತಕ"],
        "ml": ["നോട്ട്ബുക്ക്"],
        "or": ["ଖାତା", "ନୋଟବୁକ୍"],
        "bho": ["कापी", "नोटबुक"],
    },
    "Pen": {
        "en": ["pen", "ball pen"],
        "hi": ["पेन", "कलम"],
        "hing": ["kalam", "pen"],
        "bn": ["কলম", "পেন"],
        "ta": ["பேனா", "பென்"],
        "te": ["పెన్ను", "పెన్"],
        "mr": ["पेन"],
        "gu": ["પેન"],
        "pa": ["ਪੈੱਨ", "ਕਲਮ"],
        "kn": ["ಪೆನ್", "ಲೇಖನಿ"],
        "ml": ["പേന", "പെൻ"],
        "or": ["କଲମ", "ପେନ୍"],
        "bho": ["कलम", "पेन"],
    },
}


def get_flattened_aliases() -> dict[str, list[str]]:
    """Return canonical product name -> deduplicated list of lowercase aliases across all languages."""
    flattened: dict[str, list[str]] = {}
    for product_name, lang_buckets in MULTILINGUAL_ALIASES.items():
        seen: set[str] = set()
        aliases: list[str] = []
        for alias_list in lang_buckets.values():
            for alias in alias_list:
                norm = alias.strip().lower()
                if norm and norm not in seen:
                    seen.add(norm)
                    aliases.append(norm)
        flattened[product_name] = aliases
    return flattened


# Flattened lookup: lowercase alias -> canonical product name (lowercase)
BUILTIN_ALIAS_TO_PRODUCT: dict[str, str] = {
    alias: product_name.lower()
    for product_name, alias_list in get_flattened_aliases().items()
    for alias in alias_list
}

PRODUCT_HINDI_DISPLAY: dict[str, str] = {
    "sugar": "चीनी",
    "rice": "चावल",
    "wheat flour": "आटा",
    "cooking oil": "तेल",
    "biscuits": "बिस्कुट",
    "milk": "दूध",
    "tea": "चाय",
    "salt": "नमक",
    "dal": "दाल",
    "soap": "साबुन",
    "turmeric powder": "हल्दी पाउडर",
    "chilli powder": "लाल मिर्च पाउडर",
    "cumin seeds": "जीरा",
    "ghee": "देसी घी",
    "butter": "मक्खन",
    "namkeen": "नमकीन",
    "potato chips": "आलू चिप्स",
    "coffee": "कॉफी",
    "cold drink": "कोल्ड ड्रिंक",
    "hair oil": "नारियल तेल",
    "shampoo": "शैम्पू",
    "detergent powder": "डिटर्जेंट पाउडर",
    "dishwash bar": "बर्तन साबुन",
    "notebook": "नोटबुक",
    "pen": "पेन",
}

PRODUCT_HINGLISH_DISPLAY: dict[str, str] = {
    "sugar": "Cheeni",
    "rice": "Chawal",
    "wheat flour": "Aata",
    "cooking oil": "Tel",
    "biscuits": "Biscuits",
    "milk": "Doodh",
    "tea": "Chai",
    "salt": "Namak",
    "dal": "Dal",
    "soap": "Sabun",
    "turmeric powder": "Haldi",
    "chilli powder": "Lal Mirch",
    "cumin seeds": "Jeera",
    "ghee": "Ghee",
    "butter": "Butter",
    "namkeen": "Namkeen",
    "potato chips": "Potato Chips",
    "coffee": "Coffee",
    "cold drink": "Cold Drink",
    "hair oil": "Hair Oil",
    "shampoo": "Shampoo",
    "detergent powder": "Detergent",
    "dishwash bar": "Dishwash Bar",
    "notebook": "Notebook",
    "pen": "Pen",
}

# Automated regional display lookup built from primary alias in MULTILINGUAL_ALIASES
PRODUCT_DISPLAY_BY_LANG: dict[str, dict[str, str]] = {
    "hi": PRODUCT_HINDI_DISPLAY,
    "hing": PRODUCT_HINGLISH_DISPLAY,
}
for _code in ("bn", "ta", "te", "mr", "gu", "pa", "kn", "ml", "or", "bho"):
    PRODUCT_DISPLAY_BY_LANG[_code] = {
        _pname.lower(): _buckets[_code][0]
        for _pname, _buckets in MULTILINGUAL_ALIASES.items()
        if _buckets.get(_code)
    }

UNIT_HINDI_DISPLAY: dict[str, str] = {
    "kg": "किलो", "g": "ग्राम", "litre": "लीटर", "ml": "मिली",
    "packets": "पैकेट", "pieces": "नग", "dozen": "दर्जन", "box": "बॉक्स",
}

UNIT_HINGLISH_DISPLAY: dict[str, str] = {
    "kg": "kilo", "g": "gram", "litre": "litre", "ml": "ml",
    "packets": "packets", "pieces": "pieces", "dozen": "dozen", "box": "box",
}

UNIT_DISPLAY_BY_LANG: dict[str, dict[str, str]] = {
    "hi": UNIT_HINDI_DISPLAY,
    "hing": UNIT_HINGLISH_DISPLAY,
    "bn": {"kg": "কেজি", "g": "গ্রাম", "litre": "লিটার", "ml": "মিলি", "packets": "প্যাকেট", "pieces": "পিস", "dozen": "ডজন", "box": "বাক্স"},
    "ta": {"kg": "கிலோ", "g": "கிராம்", "litre": "லிட்டர்", "ml": "மில்லி", "packets": "பாக்கெட்", "pieces": "பீஸ்", "dozen": "டஜன்", "box": "பெட்டி"},
    "te": {"kg": "కిలో", "g": "గ్రాము", "litre": "లీటర్", "ml": "మిల్లీ", "packets": "ప్యాకెట్", "pieces": "పీస్", "dozen": "డజను", "box": "బాక్స్"},
    "mr": {"kg": "किलो", "g": "ग्रॅम", "litre": "लिटर", "ml": "मिली", "packets": "पॅकेट", "pieces": "नग", "dozen": "डझन", "box": "बॉक्स"},
    "gu": {"kg": "કિલો", "g": "ગ્રામ", "litre": "લિટર", "ml": "મિલી", "packets": "પેકેટ", "pieces": "નંગ", "dozen": "ડઝન", "box": "બોક્સ"},
    "pa": {"kg": "ਕਿਲੋ", "g": "ਗ੍ਰਾਮ", "litre": "ਲੀਟਰ", "ml": "ਮਿਲੀ", "packets": "ਪੈਕਟ", "pieces": "ਪੀਸ", "dozen": "ਦਰਜਨ", "box": "ਡੱਬਾ"},
    "kn": {"kg": "ಕಿಲೋ", "g": "ಗ್ರಾಂ", "litre": "ಲೀಟರ್", "ml": "ಮಿಲಿ", "packets": "ಪ್ಯಾಕೆಟ್", "pieces": "ಪೀಸ್", "dozen": "ಡಜನ್", "box": "ಬಾಕ್ಸ್"},
    "ml": {"kg": "കിലോ", "g": "ഗ്രാം", "litre": "ലിറ്റർ", "ml": "മില്ലി", "packets": "പാക്കറ്റ്", "pieces": "പീസ്", "dozen": "ഡസൻ", "box": "ബോക്സ്"},
    "or": {"kg": "କିଲୋ", "g": "ଗ୍ରାମ", "litre": "ଲିଟର", "ml": "ମିଲି", "packets": "ପ୍ୟାକେଟ", "pieces": "ପିସ୍", "dozen": "ଡଜନ", "box": "ବାକ୍ସ"},
    "bho": {"kg": "किलो", "g": "ग्राम", "litre": "लीटर", "ml": "मिली", "packets": "पैकेट", "pieces": "पीस", "dozen": "दर्जन", "box": "डिब्बा"},
}


def get_product_display_name(name: str, lang: str) -> str:
    return PRODUCT_DISPLAY_BY_LANG.get(lang, {}).get(name.lower(), name)


def get_unit_display_name(unit: str, lang: str) -> str:
    return UNIT_DISPLAY_BY_LANG.get(lang, {}).get(unit.lower(), unit)


_TOKEN_CHAR = BOUNDARY_CHARS


def _contains_whole_phrase(phrase: str, text: str) -> bool:
    pattern = rf"(?<![{_TOKEN_CHAR}]){re.escape(phrase)}(?![{_TOKEN_CHAR}])"
    return bool(re.search(pattern, text))


def match_product(name: str, db: Session) -> Optional[Product]:
    """Match a product by alias (exact, built-in multilingual, word-boundary, or fuzzy) or product name."""
    normalised = re.sub(r"\s+", " ", name.strip().lower())
    if not normalised:
        return None

    # 1. Exact DB alias match
    alias_row = db.query(ProductAlias).filter(ProductAlias.alias == normalised).first()
    if alias_row:
        return alias_row.product

    products = db.query(Product).all()
    products_by_name = {p.name.lower(): p for p in products}

    # 2. Exact built-in multilingual alias match
    if normalised in BUILTIN_ALIAS_TO_PRODUCT:
        target = BUILTIN_ALIAS_TO_PRODUCT[normalised]
        if target in products_by_name:
            return products_by_name[target]

    # 3. Exact product name match (case-insensitive)
    if normalised in products_by_name:
        return products_by_name[normalised]

    # 4. Longest whole-word built-in alias match within phrase
    for alias, target in sorted(BUILTIN_ALIAS_TO_PRODUCT.items(), key=lambda kv: len(kv[0]), reverse=True):
        if target in products_by_name and _contains_whole_phrase(alias, normalised):
            return products_by_name[target]

    # 5. Longest whole-word DB alias match within phrase
    aliases = sorted(db.query(ProductAlias).all(), key=lambda a: len(a.alias), reverse=True)
    for a in aliases:
        if _contains_whole_phrase(a.alias, normalised):
            return a.product

    # 6. Product name whole-word or startswith match
    for p in sorted(products, key=lambda pr: len(pr.name), reverse=True):
        pname = p.name.lower()
        if _contains_whole_phrase(pname, normalised):
            return p
        if len(normalised) >= 3 and (pname.startswith(normalised) or normalised.startswith(pname)):
            return p

    # 7. Prefix / substring alias fallback for minor typos (require >= 3 chars)
    if len(normalised) >= 3:
        for a in aliases:
            if len(a.alias) >= 3 and (a.alias.startswith(normalised) or normalised.startswith(a.alias)):
                return a.product
        for alias, target in BUILTIN_ALIAS_TO_PRODUCT.items():
            if len(alias) >= 3 and target in products_by_name:
                if alias.startswith(normalised) or normalised.startswith(alias):
                    return products_by_name[target]

    return None
