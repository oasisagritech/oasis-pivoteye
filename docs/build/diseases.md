# Potato diseases PivotEye looks for

The list lives in `pivoteye/hub/diseases.py`. A photo shows a **sign**. The person who checks the
plant, or a laboratory, names the **cause**. That is why three different diseases share the sign
"wilting plants".

| Disease | Arabic | Cause | Group | What a camera above can show | How to confirm |
|---|---|---|---|---|---|
| Late blight | اللفحة المتأخرة (الندوة المتأخرة) | *Phytophthora infestans* | Water molds (fungus-like) | Late blight spots | Look under the leaf in the early morning for white growth at the edge of the spot |
| Early blight | اللفحة المبكرة (الندوة المبكرة) | *Alternaria solani* | Fungal diseases | Early blight type spots | Dark spots with rings like a target, older leaves first; laboratory to separate it from black dot |
| Black dot | النقطة السوداء | *Colletotrichum coccodes* | Fungal diseases | Early blight type spots | Tiny black dots on stems and tubers; on leaves it looks almost the same as early blight |
| Gray mold | العفن الرمادي | *Botrytis cinerea* | Fungal diseases | Gray mold | Gray fuzzy growth on wet, damaged or old leaves |
| White mold | العفن الأبيض | *Sclerotinia sclerotiorum* | Fungal diseases | White mold on stems | Open the stem: hard black grains inside |
| Powdery mildew | البياض الدقيقي | *Golovinomyces species* | Fungal diseases | White powder on leaves | White powder that rubs off with a finger |
| Fusarium wilt | الذبول الفيوزاريومي | *Fusarium species* | Fungal diseases | Wilting plants | Laboratory test |
| Verticillium wilt (early dying) | ذبول الفرتيسيليوم (الموت المبكر) | *Verticillium species* | Fungal diseases | Wilting plants | Laboratory test |
| Black scurf and stem canker | القشرة السوداء وتقرح الساق | *Rhizoctonia solani* | Fungal diseases | Nothing from above: dig | Dig up a weak plant: brown sores on the underground stem, black crusts on tubers |
| Brown rot (bacterial wilt) | العفن البني (الذبول البكتيري) | *Ralstonia solanacearum* | Bacterial diseases | Wilting plants | Hang a cut stem in clear water: milky threads stream out. Then a laboratory test |
| Blackleg and soft rot | الساق السوداء والعفن الطري | *Pectobacterium and Dickeya species* | Bacterial diseases | Black stem base | Black, slimy stem base that pulls out easily |
| Common scab | الجرب العادي | *Streptomyces species* | Bacterial diseases | Nothing from above: dig | On tubers only: rough corky spots at harvest |
| Potato leafroll virus | فيروس التفاف أوراق البطاطس | *Potato leafroll virus* | Virus diseases | Mosaic or rolled leaves | Laboratory test |
| Potato virus Y (mosaic) | فيروس البطاطس واي (تبرقش) | *Potato virus Y* | Virus diseases | Mosaic or rolled leaves | Laboratory test |
| Alfalfa mosaic virus | فيروس تبرقش البرسيم الحجازي | *Alfalfa mosaic virus* | Virus diseases | Mosaic or rolled leaves | Laboratory test |

## What is known about them in Egypt

- Black scurf: found in all surveyed governorates (https://journals.ekb.eg/article_46380.html).
- Late blight: https://journals.ekb.eg/article_176007.html
- Common scab: https://ajas.journals.ekb.eg/article_354479.html
- Brown rot: https://doi.org/10.1186/s40529-023-00393-w and https://doi.org/10.1186/s40529-023-00402-y
- Blackleg and soft rot: https://doi.org/10.1186/s12934-023-02101-6 and https://doi.org/10.1016/j.micpath.2018.05.032
- Potato virus Y: https://doi.org/10.1094/PDIS-02-17-0275-RE
- Leafroll and alfalfa mosaic viruses: https://doi.org/10.1515/znc-2018-0033
- No Egyptian potato field survey was found for black dot, gray mold, white mold, powdery mildew,
  Fusarium wilt or Verticillium wilt. They are in the list because potato guides describe them
  (https://www.ontario.ca/page/common-potato-diseases-and-physiological-problems).

The stem-in-water test for brown rot is from EU Directive 2006/63
(https://www.legislation.gov.uk/eudr/2006/63). It is a field hint; only a laboratory confirms.

## Another crop

Replace the rows of `DISEASES` (and `SIGNS` if the signs differ). The hub, dashboard and score
follow the list.
