"""The potato diseases PivotEye looks for, and what a photo can and cannot say about each.

Two levels, on purpose. A SIGN is what a camera above the crop can show (spots, wilting, white
powder); the detector only ever outputs signs. A DISEASE is the living cause. Several causes can
share one sign (a wilting plant may have brown rot, Fusarium or Verticillium), so the cause is
named by the person who checks the plant, or by a laboratory, never by the photo.

`sign` is None for diseases that a camera above the crop cannot show at all.
Sources for each entry: docs/build/diseases.md.
"""
from __future__ import annotations

from dataclasses import dataclass

GROUPS: dict[str, dict[str, str]] = {
    "water_mold": {"en": "Water molds (fungus-like)", "ar": "الفطريات البيضية (شبيهة بالفطريات)"},
    "fungus": {"en": "Fungal diseases", "ar": "الأمراض الفطرية"},
    "bacterium": {"en": "Bacterial diseases", "ar": "الأمراض البكتيرية"},
    "virus": {"en": "Virus diseases", "ar": "الأمراض الفيروسية"},
}

# What the detector may report: the class names of the ONNX model.
SIGNS: dict[str, dict[str, str]] = {
    "late_blight": {"en": "Late blight spots", "ar": "بقع اللفحة المتأخرة"},
    "early_blight": {"en": "Early blight type spots", "ar": "بقع تشبه اللفحة المبكرة"},
    "gray_mold": {"en": "Gray mold", "ar": "العفن الرمادي"},
    "white_mold": {"en": "White mold on stems", "ar": "عفن أبيض على السيقان"},
    "powdery_mildew": {"en": "White powder on leaves", "ar": "مسحوق أبيض على الأوراق"},
    "blackleg": {"en": "Black stem base", "ar": "اسوداد قاعدة الساق"},
    "virus": {"en": "Mosaic or rolled leaves", "ar": "تبرقش أو التفاف الأوراق"},
    "wilt": {"en": "Wilting plants", "ar": "نباتات ذابلة"},
}

_LAB = {"en": "Laboratory test", "ar": "فحص معملي"}


@dataclass(frozen=True)
class Disease:
    id: str
    group: str
    sign: str | None
    agent: str
    name: dict[str, str]
    confirm: dict[str, str]
    warning: dict[str, str] | None = None


DISEASES: tuple[Disease, ...] = (
    Disease("late_blight", "water_mold", "late_blight", "Phytophthora infestans",
            {"en": "Late blight", "ar": "اللفحة المتأخرة (الندوة المتأخرة)"},
            {"en": "Look under the leaf in the early morning for white growth at the edge of the spot",
             "ar": "افحص أسفل الورقة في الصباح الباكر: نمو أبيض عند حافة البقعة"}),
    Disease("early_blight", "fungus", "early_blight", "Alternaria solani",
            {"en": "Early blight", "ar": "اللفحة المبكرة (الندوة المبكرة)"},
            {"en": "Dark spots with rings like a target, older leaves first; laboratory to separate it from black dot",
             "ar": "بقع داكنة بحلقات متداخلة، تبدأ بالأوراق القديمة؛ المعمل يفرّقها عن النقطة السوداء"}),
    Disease("black_dot", "fungus", "early_blight", "Colletotrichum coccodes",
            {"en": "Black dot", "ar": "النقطة السوداء"},
            {"en": "Tiny black dots on stems and tubers; on leaves it looks almost the same as early blight",
             "ar": "نقاط سوداء دقيقة على السيقان والدرنات؛ وعلى الأوراق تكاد تطابق اللفحة المبكرة"}),
    Disease("gray_mold", "fungus", "gray_mold", "Botrytis cinerea",
            {"en": "Gray mold", "ar": "العفن الرمادي"},
            {"en": "Gray fuzzy growth on wet, damaged or old leaves", "ar": "نمو رمادي زغبي على الأوراق الرطبة أو المجروحة أو القديمة"}),
    Disease("white_mold", "fungus", "white_mold", "Sclerotinia sclerotiorum",
            {"en": "White mold", "ar": "العفن الأبيض"},
            {"en": "Open the stem: hard black grains inside", "ar": "افتح الساق: حبيبات سوداء صلبة بالداخل"}),
    Disease("powdery_mildew", "fungus", "powdery_mildew", "Golovinomyces species",
            {"en": "Powdery mildew", "ar": "البياض الدقيقي"},
            {"en": "White powder that rubs off with a finger", "ar": "مسحوق أبيض يزول بالإصبع"}),
    Disease("fusarium_wilt", "fungus", "wilt", "Fusarium species",
            {"en": "Fusarium wilt", "ar": "الذبول الفيوزاريومي"}, _LAB),
    Disease("verticillium_wilt", "fungus", "wilt", "Verticillium species",
            {"en": "Verticillium wilt (early dying)", "ar": "ذبول الفرتيسيليوم (الموت المبكر)"}, _LAB),
    Disease("black_scurf", "fungus", None, "Rhizoctonia solani",
            {"en": "Black scurf and stem canker", "ar": "القشرة السوداء وتقرح الساق"},
            {"en": "Dig up a weak plant: brown sores on the underground stem, black crusts on tubers",
             "ar": "اقلع نباتاً ضعيفاً: تقرحات بنية على الساق تحت التربة وقشور سوداء على الدرنات"}),
    Disease("brown_rot", "bacterium", "wilt", "Ralstonia solanacearum",
            {"en": "Brown rot (bacterial wilt)", "ar": "العفن البني (الذبول البكتيري)"},
            {"en": "Hang a cut stem in clear water: milky threads stream out. Then a laboratory test",
             "ar": "علّق ساقاً مقطوعة في ماء صافٍ: تنزل خيوط لبنية. ثم فحص معملي"},
            {"en": "Brown rot is a controlled disease. Do not move plants, tubers or soil from this spot, "
                   "clean boots and tools, and call the plant-health authority for an official test.",
             "ar": "العفن البني مرض خاضع للرقابة. لا تنقل نباتات أو درنات أو تربة من هذا المكان، "
                   "ونظّف الأحذية والأدوات، واتصل بجهة الحجر الزراعي لإجراء فحص رسمي."}),
    Disease("blackleg", "bacterium", "blackleg", "Pectobacterium and Dickeya species",
            {"en": "Blackleg and soft rot", "ar": "الساق السوداء والعفن الطري"},
            {"en": "Black, slimy stem base that pulls out easily", "ar": "قاعدة ساق سوداء لزجة تنخلع بسهولة"}),
    Disease("common_scab", "bacterium", None, "Streptomyces species",
            {"en": "Common scab", "ar": "الجرب العادي"},
            {"en": "On tubers only: rough corky spots at harvest", "ar": "على الدرنات فقط: بقع فلينية خشنة عند الحصاد"}),
    Disease("leafroll_virus", "virus", "virus", "Potato leafroll virus",
            {"en": "Potato leafroll virus", "ar": "فيروس التفاف أوراق البطاطس"}, _LAB),
    Disease("potato_virus_y", "virus", "virus", "Potato virus Y",
            {"en": "Potato virus Y (mosaic)", "ar": "فيروس البطاطس واي (تبرقش)"}, _LAB),
    Disease("alfalfa_mosaic_virus", "virus", "virus", "Alfalfa mosaic virus",
            {"en": "Alfalfa mosaic virus", "ar": "فيروس تبرقش البرسيم الحجازي"}, _LAB),
)

BY_ID = {d.id: d for d in DISEASES}
# Trusted by the plain `model_is_field_trained: true` switch, as before this list existed.
FIRST_LABELS = frozenset({"late_blight", "early_blight", "virus", "wilt"})


def is_suspected(label: str, field_trained: bool, trusted: frozenset[str] | None) -> bool:
    """A finding stays "suspected" until the model was trained on this farm AND this label passed.

    Without a `trusted_labels` list only the first four labels are trusted, as before."""
    return not (field_trained and label in (FIRST_LABELS if trusted is None else trusted))
