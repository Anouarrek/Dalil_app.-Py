# DALIL — دليل ذكي للعناوين والمرافق

تطبيق ويب تفاعلي مبني باستخدام Streamlit لعرض العناوين والمرافق الاجتماعية على خريطة، مع البحث والتصفية وتنزيل النتائج.

## التشغيل محلياً

يتطلب Python 3.10 أو أحدث.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

ثم افتح الرابط المحلي الذي يظهر في الطرفية (عادةً `http://localhost:8501`).

## إدخال البيانات

- **CSV:** يجب أن يحتوي على عمودي خط العرض وخط الطول. يتيح التطبيق تحديدهما عند الرفع.
- **GeoJSON / JSON:** ملف جغرافي يحتوي على هندسة المعالم.
- **GeoPackage:** ملف `.gpkg`.
- **Shapefile:** ارفع مجموعة الملفات داخل أرشيف ZIP.

بعد التحميل، اختر حقول الاسم والتصنيف والعنوان لتفعيل التلميحات والبحث والتصفية. يمكن تنزيل النتائج المحددة بصيغة GeoJSON.

> تُحمّل البيانات أثناء جلسة التطبيق ولا تُحفظ في المستودع.

## النشر على Streamlit Community Cloud

اربط هذا المستودع في [Streamlit Community Cloud](https://share.streamlit.io/)، وحدد `app.py` كملف التطبيق. سيقوم Streamlit بتثبيت الحزم من `requirements.txt`.
