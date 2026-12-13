"""The assistant's fixed sentences in Roman Urdu and Urdu: the application's own questions, hints
and short replies, so a Seller who writes in either is asked in it too. Looked up by the exact
English sentence; a sentence without an entry (one that holds changing words) stays English."""

from dataclasses import replace

from apps.assistant.planner import NextStep

LANGUAGES = ("en", "roman_urdu", "urdu")

_TEXT = {
    "What is the area of the property, with its unit?": (
        "Property ka area kitna hai? Saath unit bhi batayein (marla, gaz, sq ft).",
        "پراپرٹی کا رقبہ کتنا ہے؟ ساتھ اکائی بھی بتائیں (مرلہ، گز، مربع فٹ)۔",
    ),
    "What price are you asking, in rupees?": (
        "Aap kitni qeemat maang rahe hain (rupees mein)?",
        "آپ کتنی قیمت مانگ رہے ہیں (روپوں میں)؟",
    ),
    "What title would you like for the listing (at least 10 characters)?": (
        "Listing ka title kya rakhna chahenge (kam az kam 10 harf)?",
        "لسٹنگ کا عنوان کیا رکھنا چاہیں گے (کم از کم 10 حروف)؟",
    ),
    "Is that the total price, or a price per unit of area?": (
        "Kya yeh kul qeemat hai, ya per unit area qeemat?",
        "کیا یہ کل قیمت ہے یا فی یونٹ رقبہ قیمت؟",
    ),
    "How often is the rent paid?": (
        "Kiraya kis muddat ke liye hai (rozana, haftawar, mahana ya salana)?",
        "کرایہ کس مدت کے لیے ہے (روزانہ، ہفتہ وار، ماہانہ یا سالانہ)؟",
    ),
    "All required details are filled in. You can review your listing now.": (
        "Tamam zaroori tafseelat mukammal hain. Ab aap apni listing ka jaiza le sakte hain.",
        "تمام ضروری تفصیلات مکمل ہیں۔ اب آپ اپنی لسٹنگ کا جائزہ لے سکتے ہیں۔",
    ),
    "What does it have, and what is nearby? Tap all that apply.": (
        "Is mein kya kya hai, aur qareeb kya hai? Jo bhi ho chun lein.",
        "اس میں کیا کیا ہے، اور قریب کیا ہے؟ جو بھی ہو چن لیں۔",
    ),
    "What condition is it in?": ("Property ki halat kaisi hai?", "پراپرٹی کی حالت کیسی ہے؟"),
    "Does it come furnished?": ("Kya yeh furnished hai?", "کیا یہ فرنشڈ ہے؟"),
    "How many cars can park there?": (
        "Wahan kitni gaariyan park ho sakti hain?",
        "وہاں کتنی گاڑیاں کھڑی ہو سکتی ہیں؟",
    ),
    "Is there a lift in the building?": ("Building mein lift hai?", "عمارت میں لفٹ ہے؟"),
    "Does it have a balcony or terrace?": ("Balcony ya terrace hai?", "بالکونی یا ٹیرس ہے؟"),
    "Is there backup electricity?": ("Backup bijli ka intezam hai?", "بیک اپ بجلی کا انتظام ہے؟"),
    "Is there a servant quarter?": ("Servant quarter hai?", "سرونٹ کوارٹر ہے؟"),
    "Which year was it built?": ("Yeh kis saal bani thi?", "یہ کس سال بنی تھی؟"),
    "Is it a corner plot?": ("Kya yeh corner plot hai?", "کیا یہ کارنر پلاٹ ہے؟"),
    "Does it face a park?": ("Kya yeh park ke saamne hai?", "کیا یہ پارک کے سامنے ہے؟"),
    "Does it have a boundary wall?": ("Boundary wall bani hui hai?", "چار دیواری بنی ہوئی ہے؟"),
    "What is the possession status?": ("Possession ki kya surat hai?", "قبضے کی کیا صورت ہے؟"),
    "What kind of road is it on?": ("Yeh kis tarah ki sarak par hai?", "یہ کس طرح کی سڑک پر ہے؟"),
    "Is the price negotiable?": (
        "Kya qeemat par baat ho sakti hai?",
        "کیا قیمت پر بات ہو سکتی ہے؟",
    ),
    "When can the buyer move in?": (
        "Khareedar kab shift ho sakta hai?",
        "خریدار کب منتقل ہو سکتا ہے؟",
    ),
    "Which ownership document do you have?": (
        "Aap ke paas malkiyat ka kaunsa kaghaz hai?",
        "آپ کے پاس ملکیت کا کون سا کاغذ ہے؟",
    ),
    "How much is the security deposit?": ("Security deposit kitna hai?", "سیکیورٹی ڈپازٹ کتنا ہے؟"),
    "Who may rent it?": ("Kiraye par kaun le sakta hai?", "کرائے پر کون لے سکتا ہے؟"),
    "Are pets allowed?": ("Paaltu janwar rakhne ki ijazat hai?", "پالتو جانور رکھنے کی اجازت ہے؟"),
    "Now add some photos. Listings with photos get far more attention from buyers.": (
        "Ab kuch tasveerein laga dein. Tasveeron wali listing par khareedar zyada aate hain.",
        "اب کچھ تصاویر لگا دیں۔ تصاویر والی لسٹنگ پر خریدار زیادہ آتے ہیں۔",
    ),
    "How big is it? Just the number is fine.": (
        "Yeh kitni bari hai? Sirf number bhi kaafi hai.",
        "یہ کتنی بڑی ہے؟ صرف نمبر بھی کافی ہے۔",
    ),
    "Which unit is that area in: marla, square yards or square feet?": (
        "Yeh area kis unit mein hai: marla, gaz ya square feet?",
        "یہ رقبہ کس اکائی میں ہے: مرلہ، گز یا مربع فٹ؟",
    ),
    "How many bedrooms does it have?": ("Is mein kitne bedroom hain?", "اس میں کتنے بیڈروم ہیں؟"),
    "How many bathrooms does it have?": (
        "Is mein kitne bathroom hain?",
        "اس میں کتنے باتھ روم ہیں؟",
    ),
    "Which area or society is it in?": (
        "Yeh kis area ya society mein hai?",
        "یہ کس علاقے یا سوسائٹی میں ہے؟",
    ),
    "Which city is it in?": ("Yeh kis shehar mein hai?", "یہ کس شہر میں ہے؟"),
    # hints
    "Tap one or type the name. Buyers see the area, never your address.": (
        "Ek chunein ya naam likhein. Khareedar ko sirf area dikhta hai, aap ka pata nahi.",
        "ایک چنیں یا نام لکھیں۔ خریدار کو صرف علاقہ دکھتا ہے، آپ کا پتہ نہیں۔",
    ),
    "A short, clear line a buyer will notice. Write your own.": (
        "Ek chhoti, saaf line jo khareedar ki nazar mein aaye. Khud likhein.",
        "ایک مختصر واضح سطر خود لکھیں۔",
    ),
    "For example: 5 marla, 500 sq yd (gaz) or 1,200 sq ft. Roman Urdu is fine too.": (
        "Misal: 5 marla, 500 gaz ya 1,200 sq ft.",
        "مثال: 5 مرلہ، 500 گز یا 1,200 مربع فٹ۔",
    ),
    "For example: 1.5 crore, 85 lakh, or 120000 a month for a rent.": (
        "Misal: 1.5 crore, 85 lakh, ya kiraye ke liye 120000 mahana.",
        "مثال: 1.5 کروڑ، 85 لاکھ، یا کرائے کے لیے 120000 ماہانہ۔",
    ),
    "Tap a number, or type it: teen bedroom do bathroom works too.": (
        "Number chunein, ya likhein: teen bedroom do bathroom.",
        "تعداد چنیں، یا لکھیں: تین بیڈروم دو باتھ روم۔",
    ),
    "Tap a number, or type it.": ("Number chunein, ya likhein.", "تعداد چنیں، یا لکھیں۔"),
    "A short, clear line a buyer will notice. Tap the suggestion, or write your own.": (
        "Ek chhoti, saaf line jo khareedar ki nazar mein aaye. Tajweez chunein ya khud likhein.",
        "ایک مختصر واضح سطر۔ نیچے دی گئی تجویز چنیں یا خود لکھیں۔",
    ),
    "Most sellers mean the total price.": (
        "Aksar log kul qeemat hi batate hain.",
        "اکثر لوگ کل قیمت ہی بتاتے ہیں۔",
    ),
    "Most homes are rented by the month.": (
        "Zyada tar ghar mahana kiraye par diye jaate hain.",
        "زیادہ تر گھر ماہانہ کرائے پر دیے جاتے ہیں۔",
    ),
}
# short replies the application writes without a model
SKIPPED = {
    "en": (
        "No problem at all. We can leave {what} for the form, whenever you are ready.",
        "That is fine! {what} can wait for the form. Let us carry on.",
    ),
    "roman_urdu": (
        "Koi baat nahi! {what} ko form ke liye chhor dete hain, jab aap tayyar hon.",
        "Theek hai! {what} form mein baad mein ho jayega. Aage barhte hain.",
    ),
    "urdu": (
        "کوئی بات نہیں! {what} کو فارم کے لیے چھوڑ دیتے ہیں، جب آپ تیار ہوں۔",
        "ٹھیک ہے! {what} فارم میں بعد میں ہو جائے گا۔ آگے بڑھتے ہیں۔",
    ),
}
FINISHED = {
    "en": ("Lovely, that is plenty of detail. Thank you!",),
    "roman_urdu": ("Bahut khoob, itni tafseel kaafi hai. Shukriya!",),
    "urdu": ("بہت خوب، اتنی تفصیل کافی ہے۔ شکریہ!",),
}
WHICH_AREA = {
    "en": "Which one is it? Please tap it.",
    "roman_urdu": "In mein se kaunsa hai? Chun lein.",
    "urdu": "ان میں سے کون سا ہے؟ چن لیں۔",
}
SAVED = {
    "en": ("Thank you, noted!", "Lovely, that is saved.", "Perfect, got it."),
    "roman_urdu": (
        "Shukriya, note kar liya!",
        "Bahut khoob, save ho gaya.",
        "Theek hai, samajh gaya.",
    ),
    "urdu": ("شکریہ، نوٹ کر لیا!", "بہت خوب، محفوظ ہو گیا۔", "ٹھیک ہے، سمجھ گیا۔"),
}


def pick(language: str) -> str:
    return language if language in LANGUAGES else "en"


def text(sentence: str, language: str) -> str:
    entry = _TEXT.get(sentence)
    if entry is None or pick(language) == "en":
        return sentence
    return entry[0] if language == "roman_urdu" else entry[1]


def step(next_step: NextStep | None, language: str) -> NextStep | None:
    """`next_step` with its question and hint in `language` (unchanged for English)."""
    if next_step is None or pick(language) == "en":
        return next_step
    return replace(
        next_step, question=text(next_step.question, language), hint=text(next_step.hint, language)
    )
