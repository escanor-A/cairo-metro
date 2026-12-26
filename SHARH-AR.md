# شرح `cairo-metro` سطر بسطر

مشروعين ملفات: `network.py` فيه بيانات الشبكة، و`metro.py` فيه الكود اللي بيحسب الطريق. بايثون عادي من غير أي package.

## الفكرة قبل الكود

مترو القاهرة تلات خطوط وخمس محطات تحويل. الصعوبة كلها في التحويلات: الطريق اللي شكله قصير على الخريطة ممكن يحتاج تحويلين، والتحويل لازم يكون في محطة بتخدم الخطين مع بعض.

والخط التالت فيه فخ: مش خط مستقيم. بيمشي من عدلي منصور لحد الكيت كات، وبعدين **بيتشعب**: فرع لمحور روض الفرج وفرع لجامعة القاهرة. أي قائمة بتتعامل مع الخط التالت كسلسلة واحدة هتطلع طريق من محور روض الفرج لجامعة القاهرة في ٦ محطات من خلال وصلة مش موجودة أصلاً. الطريق الحقيقي بيرجع للكيت كات تاني.

## `network.py` — البيانات

```python
PATHS = (
    ("Line 1", ("Helwan", "Ain Helwan", ...)),
    ("Line 2", (...)),
    ("Line 3", ("Adly Mansour", ..., "Kit Kat")),
    ("Line 3", ("Kit Kat", "Sudan", ..., "Rod al-Farag Corridor")),
    ("Line 3", ("Kit Kat", "Tawfikia", ..., "Cairo University")),
)
```

- كل عنصر هو (اسم الخط، المحطات بالترتيب). الخط التالت مكرر تلات مرات: العمود الأساسي، وفرعين بيبدأوا من الكيت كات. التكرار ده هو اللي بيمنع الوصلة الوهمية.
- المحطات المحورية (زي الكيت كات) مكتوبة في أول كل فرع، فالمحطة الواحدة بتظهر في أكتر من path، والـ graph بعدين بيجمعهم.

```python
NAMES = {"Helwan": "حلوان", ...}
ALIASES = {"giza": "Giza station", ...}
```

- `NAMES` بيربط الاسم الإنجليزي المنشور بالاسم العربي اللي مكتوب على اللافتة. مفيش اسم مخترع: كلهم منقولين من الجدول المنشور.
- `ALIASES` فيها الطرق اللي الناس بتكتب بيها أسماء مش مطابقة للاسم المنشور (`giza` بدل `Giza station`). مكتوبة بالاسم، مش مخمّنة وقت التشغيل.

## `normalize` — توحيد الاسم قبل المقارنة

```python
    text = text.strip().lower()
    text = "".join(ch for ch in text if ch not in HARAKAT)
```

- `lower()` للاتيني، وفلتر بيشيل التشكيل والتطويل من العربي (نفس فكرة `arabic-names`).
- `"".join(... for ch in text if ...)` هو comprehension جوه join: بيمشي على الحروف ويحتفظ باللي مش في `HARAKAT`.

```python
    text = text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
    text = text.replace(YAA, "ي").replace("ة", "ه")
```

- أشكال الألف الأربعة بتتوحد، والياء الأخيرة (`ى`) بتبقى `ي`، والتاء المربوطة `ة` بتبقى `ه`. النتيجة إن `العتبة` و`العتبه` بيتقارنوا بنفس الشكل.

```python
    for junk in ("-", "_", ".", "'", "’"):
        text = text.replace(junk, " ")
    return " ".join(text.split())
```

- الشرطات والنقط بتتحول لمسافة، و`" ".join(text.split())` بتشيل المسافات الزيادة من غير regex: `split()` بترجع الكلمات، و`join` بترجعهم بمسافة واحدة.

```python
def squeeze(text):
    return normalize(text).replace(" ", "")
```

- نسخة من غير مسافات، عشان `El Maadi` و`El-Maadi` يبقوا نفس الحاجة في البحث الجزئي.

## `resolve` — من اللي المستخدم كتبه لاسم المحطة

```python
    if text in network.NAMES:
        return text
```

- أسرع حالة أولاً: الاسم مطابق بالحرف. بعدها بنجرب الأشكال الموحدة، وبعدها العربي، وبعدها الـ aliases.

```python
    for station, arabic in network.NAMES.items():
        if normalize(arabic) == wanted:
            return station
```

- لو المستخدم كتب بالعربي، بنقارن بالاسم العربي الموحد ونرجع الاسم الإنجليزي المنشور. ده اللي بيخلي `metro.py العتبة المنيب` يشتغل.

```python
    if len(squeeze(text)) >= 3:
        hits = [...]
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            raise SystemExit(...)
```

- البحث الجزئي بس لما الاسم 3 حروف أو أكتر، عشان حرفين يجيبوا نص الشبكة.
- لو أكتر من محطة طلعت، بنرفض ونعرض الاختيارات بدل ما نختار واحدة عشوائية. الغلط في اسم المحطة معناه طريق غلط.

## `build` — الـ graph

```python
    neighbours = {station: set() for station in network.NAMES}
    lines_at = {station: set() for station in network.NAMES}
```

- `neighbours`: المحطات اللي على بعد محطة واحدة. `lines_at`: الخطوط اللي بتخدم المحطة. الاتنين `set` عشان التكرار ميتحسبش مرتين (الكيت كات مذكور في تلات paths).

```python
        for here, there in zip(stations, stations[1:]):
            neighbours[here].add(there)
            neighbours[there].add(here)
```

- `zip(stations, stations[1:])` بتطلع كل زوج متجاور: (1،2)، (2،3)... من غير `range` ولا indexes.
- الإضافة في الاتجاهين لأن المترو بيمشي في الاتجاهين.

## `route` — أقصر طريق

```python
    start, end = resolve(start), resolve(end)
    if start == end:
        return {"start": start, "end": end, "stops": 0, "changes": 0, "segments": []}
```

- الحالة البسيطة الأول: نفس المحطة، صفر محطات. من غير الحالة دي الـ search هيدور على طريق لمحطة هي نفسها.

```python
    best = {}
    came_from = {}
    heap = []
    for line in sorted(lines_at[start]):
        state = (start, line)
        best[state] = (0, 0)
        heapq.heappush(heap, (0, 0, start, line))
```

- الحالة (state) مش المحطة بس، لكن (المحطة، الخط اللي راكب عليه). ليه؟ لأن نفس المحطة على خطين مختلفين مش نفس الحاجة: لو نسينا الخط، مش هنعرف نحسب التحويلات.
- البداية بتتكرر لكل خط بيخدم محطة البداية، بتكلفة (0 محطات، 0 تحويلات).

```python
        stops, changes, station, line = heapq.heappop(heap)
        if best.get(state, (10 ** 9, 10 ** 9)) < (stops, changes):
            continue
```

- `heapq` بتطلع أقل تكلفة الأول. الشرط ده بيمسك الحالات القديمة اللي اتحدثت بعد ما دخلت الـ heap.
- التكلفة tuple: بايثون بتقارن الـ tuples عنصر عنصر، فالأولوية للمحطات، ولو اتساوت بيتقارن عدد التحويلات. ده بالظبط "أقل محطات، وبعدين أقل تحويلات".

```python
        if station == end:
            goal = state
            break
```

- أول مرة نوصل للمحطة المطلوبة، التكلفة دي هي الأقل، فنقف.

```python
        for other in sorted(lines_at[station]):
            if other == line:
                continue
            ...
            cost = (stops, changes + 1)
```

- التحويل: نفس المحطة، خط تاني، والتكلفة **صفر محطات** وتحويل واحد. ده اللي بيخلي التحويل مش محسوب في عدد المحطات.
- `sorted()` بتخلي الترتيب ثابت بين التشغيلات، فالمخرَج مش بيتغير عشوائياً.

```python
        for other in sorted(neighbours[station]):
            if line not in lines_at[other]:
                continue
            ...
            cost = (stops + 1, changes)
```

- الركوب: محطة مجاورة، محطة زيادة، نفس عدد التحويلات.
- الشرط `line not in lines_at[other]` مهم: بيضمن إننا بنمشي على نفس الخط بس. لو شلناه، الطريق هيقفز بين خطين من غير ما يحسب تحويل.

```python
    steps = [goal]
    while steps[-1] in came_from:
        steps.append(came_from[steps[-1]])
    steps.reverse()
```

- `came_from` فيها من فين وصلنا لكل حالة. بنمشي بالعكس من الهدف للبداية، وبعدين `reverse()`، فالترتيب من البداية للهدف.

```python
    segments = []
    for station, line in steps:
        if segments and segments[-1]["line"] == line:
            segments[-1]["stations"].append(station)
        else:
            segments.append({"line": line, "stations": [station]})
```

- بنلم الخط الواحد في segment: كل ما الخط يتغير بنبدأ segment جديد. ده اللي بيطلع "الخط الأول من كذا لكذا، وبعدين تحويل".

## `describe` — الكلام اللي بيتقرأ

```python
    lines.append("  %d stop%s, %d change%s" % (stops, "" if stops == 1 else "s", ...))
```

- الـ plural: `stop` أو `stops` حسب الرقم. تفصيلة صغيرة بس بتفرق في القراءة.
- الـ segment اللي فيه محطة واحدة بس بيتخطى (`len(stations) == 1`)، لأنه مش رحلة، هو مجرد محطة تحويل.

## `list_line` — عرض الخط

```python
    for line, stations in network.PATHS:
        if normalize(line) != wanted:
            continue
```

- `--list "Line 3"` بيطبع التلات paths بتوع الخط التالت (العمود والفرعين)، وده مقصود: ده اللي بيوضح إن الخط متشعب.

## `main` — الواجهة

```python
    parser.add_argument("start", nargs="?")
    parser.add_argument("end", nargs="?")
    parser.add_argument("--list", metavar="LINE")
```

- `nargs="?"` معناه argument اختياري (واحد على الأكثر)، والتحقق إن الاتنين موجودين أو `--list` موجود بيحصل بعدين برسالة واضحة.

## الـ tests

`test_metro.py` فيه 20 اختبار بدون إنترنت، وفيهم نوعين:

- **اختبارات بيانات**: 84 محطة، كل محطة ليها اسم عربي، خمس تحويلات بالاسم بالظبط، الشبكة كلها متوصلة (BFS من حلوان بيوصل لـ 84 محطة)، والخط التالت تلات paths.
- **اختبارات طريق**: نفس المحطة، محطة واحدة، طريق على خط واحد، تحويل في السادات، تحويل في الشهداء، والفرعين بتوع الخط التالت بيتقابلوا في الكيت كات. أهم واحد فيهم هو `test_the_two_line_three_branches_meet_at_kit_kat`: لو حد رجّع الخط التالت سلسلة واحدة، الاختبار ده بيفشل.

## الفقرة اللي تقولها بصوت عالي

> مترو القاهرة تلات خطوط وخمس تحويلات، والصعوبة مش في الخطوط، الصعوبة في التحويلات. والخط التالت فيه فخ: مش مستقيم، بيتشعب عند الكيت كات لفرعين، فأي أداة بتعامله كسلسلة واحدة بتطلع طرق مش موجودة. المشروع ده بيحوّل الشبكة لـ graph: المحطات nodes، والمحطات المتجاورة edges، والتحويل في نفس المحطة بيتكلف صفر محطات. وبعدين بيدور على الطريق بأقل محطات، ولو فيه اختيارات بيختار الأقل تحويل، وبيطبع الطريق سطر سطر: الخط، من فين لفين، والتحويل فين. وبيقرا أسماء المحطات بالعربي أو الإنجليزي، وفيه عشرين اختبار بيتأكدوا من البيانات نفسها ومن الطرق.
