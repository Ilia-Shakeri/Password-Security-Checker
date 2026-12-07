"""Small, curated lists of familiar words for the offline meter."""

import string
import unicodedata
from itertools import pairwise

from zxcvbn.matching import add_frequency_lists, date_match


# This order is a rough ranking for matching, not corpus frequency data.
_WORD_GROUPS = (
    """گذرواژه رمزعبور کلمهعبور رمز عبور سلام خداحافظ سلامعلیکم دوستتدارم عاشقتم
    خوشآمدید خوشآمدی رمزمن رمزورود رمزاینترنت حسابکاربری پسورد پاسورد پسوورد
    مدیر سیستم کامپیوتر اینترنت موبایل تلگرام واتساپ اینستاگرام وایفای امنیت
    ایران تهران ایرانی پرسپولیس استقلال آزادی فوتبال قهرمان تیمملی رئال بارسلونا
    نوروز عیدنوروز یلدا چهارشنبه جمعه شنبه فروردین اردیبهشت خرداد تیر مرداد
    شهریور مهر آبان آذر دی بهمن اسفند بهار تابستان پاییز زمستان
    ایرانسل همراه‌اول شیراز اصفهان تبریز مشهد کرج رشت اهواز کرمان یزد گیلان
    مازندران گنبد خراسان شاهنامه فردوسی حافظ سعدی مولوی خیام
    محمد احمد علی مهدی رضا حسین حسن امیر امیرعلی ابوالفضل عباس اکبر رحمان رحیم
    علیرضا مرتضی سعید سعیدرضا حمید مسعود آرش آریا اشکان پارسا پوریا کیان سامان
    امین امید وحید میلاد پیمان شهاب فرهاد کوروش داریوش کامران سهراب مجید
    فاطمه زهرا زینب مریم سارا نرگس نازنین پریسا مهسا مهناز نیلوفر مینا یاسمین
    الهام هستی آتنا آیدا مبینا مهتاب دریا باران شبنم شیرین نسیم فرشته پرستو
    خدا بسمالله الله خداوند الحمدلله انشاالله یاحسین یاعلی امام مادر بابا مامان
    مادرم پدر برادر خواهر همسر فرزند خانواده عزیزم دوست عشق عاشق قلب زندگی
    تولدتولد تولدت مبارک تولدمبارک خوشحال شادی مهربان قشنگ زیبا خوشبختی
    قرمز سفید سیاه آبی سبز زرد خورشید ستاره آسمان ماه زمین برف بارون
    خانه خونه مدرسه دانشگاه دانشجو ایرانزمین فارسی پارسی فارسی‌زبان
    دوستی گل‌محمدی شقایق یاسمن گلستان گلاب انار سیب پرتقال گیلاس گردو
    شیر پلنگ عقاب گربه خرگوش اسب کبوتر پاندا سمند پراید پژو دنا
    salam khodahafez ramz ramzeoboor gozharvazhe doostetdaram iran tehran norooz
    esteglal esteghlal persepolis mashhad shiraz tabriz esfehan irancell fars iranian
    """,
    """كلمةالسر كلمةالمرور مرور مرحبا اهلا السلام عليكم السلامعليكم احبك أحبك حبيبي
    حبيبتي عربية العربي السعودية القاهرة مصر بغداد دمشق المغرب الأردن فلسطين
    محمد عبدالله فاطمة مريم يوسف عمر حسن حسين علي أحمد خالد نور رمضان مبارك عيد
    البطل النصر الهلال الاتحاد كرةالقدم العائلة المدرسة الجامعة الإنترنت سرية
    """,
    """پاسورڈ پاس‌ورڈ پاکستان پاکستانی کراچی لاہور اسلامآباد فیصلآباد راولپنڈی
    خوشآمدید شکریہ محبت زندگی دوست خاندان اسکول رمضان عید بابر عائشہ فاطمہ
    """,
    """contraseña contrasena clave secreta secreto seguridad bienvenida bienvenido
    tequiero teamo buenosdías buenosdias buenasnoches hola familia fútbol futbol
    barcelona realmadrid madrid méxico mexico españa espana argentina colombia chile
    maría maria josé jose juan pablo lucía lucia carlos sofía sofia pedro riverplate
    """,
    """motdepasse bonjour bienvenue salut jet’aime jetaime jevousaime bonsoir
    bonneannée bonneannee amour famille france français francais paris marseille
    football marie pierre camille jean sophie michel alexandre jacques soleil
    printemps liberté liberte secret admin sécurité securite ordinateur
    """,
    """passwort kennwort willkommen hallo gutenmorgen gutenacht ichliebedich
    liebedich liebe deutschland berlin hamburg münchen muenchen fußball fussball
    bayernmünchen borussia geheim geheimwort schatz familien familie sommer winter
    thomas michael andreas klaus sabine anna julia schokolade
    """,
    """пароль парольвхода привет здравствуйте добропожаловать люблю люблютебя любовь
    россия москва петербург украина київ мама папа семья солнце футбол спартак зенит
    александр алексей сергей иван анна мария наталья елена дмитрий николай владимир
    """,
    """şifre sifre parola merhaba hoşgeldiniz hosgeldiniz günaydın gunaydin iyiakşamlar
    seniseviyorum seviyorum aşk sevgilim türkiye turkiye istanbul ankara izmir futbol
    galatasaray fenerbahçe fenerbahce beşiktaş besiktas mustafa mehmet ahmet ayşe elif
    """,
    """senha senhasecreta palavra-passe palavrapasse olá ola bemvindo bemvinda
    bomdia boanoite eu_te_amo euteamo teadoro brasil portugal lisboa futebol
    flamengo corinthians palmeiras benfica vitória vitoria joão joao maria pedro ana
    """,
    """पासवर्ड गुप्तशब्द नमस्ते नमस्कार स्वागत भारत हिंदुस्तान हिन्दुस्तान दिल्ली मुंबई
    क्रिकेट परिवार दोस्त प्यार प्रेम शुभरात्रि सुप्रभात लक्ष्मी आरव पूजा राहुल सीमा
    """,
    """密码 密碼 口令 登录 登錄 欢迎 歡迎 你好 您好 我爱你 我愛你 中国 中國 北京 上海
    广州 廣州 生日快乐 生日快樂 新年快乐 新年快樂 谢谢 謝謝 吉祥 中华人民共和国
    """,
    """パスワード あいことば こんにちは ありがとう ようこそ おはよう おやすみ
    愛してる 日本 東京 大阪 富士山 さくら 桜 誕生日 おめでとう にほん
    비밀번호 암호 안녕하세요 감사합니다 사랑해 사랑합니다 대한민국 한국 서울 부산
    행복 생일축하합니다 환영합니다 축구 야구 김민준 이서연
    """,
)

DICTIONARY_NAME = "checker_common_words"
COMMON_WORDS = tuple(dict.fromkeys(word for group in _WORD_GROUPS for word in group.split()))


def register_common_words(comparison_text):
    spellings = dict.fromkeys(spelling for word in COMMON_WORDS for spelling in (word, comparison_text(word)))
    add_frequency_lists({DICTIONARY_NAME: tuple(spellings)})
    return frozenset(_letters(spelling) for spelling in spellings)


def _letters(text):
    return "".join(character for character in text.lower() if unicodedata.category(character)[0] in "LM")


def has_only_simple_additions(text: str) -> bool:
    """Recognize short extras, full dates, and predictable runs of normalized digits."""
    if any(not (character.isdecimal() or character.isspace() or character in string.punctuation)
           for character in text):
        return False
    if len(text) <= 6:
        return True

    digits = "".join(character for character in text if character.isdecimal())
    if len(text) - len(digits) > 6:
        return False
    if 4 <= len(digits) <= 8 and any(match["token"] == digits for match in date_match(digits)):
        return True
    if len(digits) < 7:
        return False

    steps = {(int(right) - int(left)) % 10 for left, right in pairwise(digits)}
    return steps in ({0}, {1}, {9})


def is_simple_word_chain(text, words):
    """Recognize a whole string made of familiar words and a few simple additions."""
    letters = _letters(text)
    additions = "".join(character for character in text if unicodedata.category(character)[0] not in "LM")
    if not letters or not has_only_simple_additions(additions):
        return False

    reachable = {0}
    for start in range(len(letters)):
        if start in reachable:
            reachable.update(end for end in range(start + 1, len(letters) + 1) if letters[start:end] in words)
    return len(letters) in reachable
