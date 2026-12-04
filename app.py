import json
import tempfile
from pathlib import Path

import folium
import geopandas as gpd
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium


st.set_page_config(
    page_title="DALIL | الدليل الذكي",
    page_icon="📍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap');
.stApp {
    background: radial-gradient(ellipse at 15% 20%, #172D55 0%, transparent 45%),
                radial-gradient(ellipse at 85% 75%, #281B50 0%, transparent 45%),
                linear-gradient(135deg, #080F1E, #101B31, #090F20);
    background-size: 200% 200%;
    animation: backgroundFlow 14s ease infinite;
    color: #F1F5F9;
    font-family: 'Cairo', sans-serif;
}
@keyframes backgroundFlow {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
.stApp::before {
    content: ""; position: fixed; inset: 0; pointer-events: none; opacity: .14;
    background-image: radial-gradient(circle, #60A5FA 1.2px, transparent 1.8px);
    background-size: 75px 75px; animation: networkMove 25s linear infinite;
}
@keyframes networkMove { from { background-position: 0 0; } to { background-position: 150px 150px; } }
[data-testid="stSidebar"] { background: #111D30; }
.block-container { position: relative; z-index: 1; padding-top: 2rem; }
[data-testid="stMetric"] {
    background: rgba(24,42,68,.8); border: 1px solid rgba(96,165,250,.3);
    border-radius: 16px; padding: 18px; transition: .3s;
}
[data-testid="stMetric"]:hover { transform: translateY(-4px); border-color: #60A5FA; }
.dalil-hero {
    text-align: center; padding: 30px 16px; border: 1px solid #42618b66;
    border-radius: 24px; background: linear-gradient(135deg,#142d50aa,#30205088);
    box-shadow: 0 0 40px #2563eb22; margin-bottom: 20px;
}
.dalil-logo { font-size: 48px; filter: drop-shadow(0 0 15px #60A5FA); }
.dalil-title { font-size: clamp(32px, 5vw, 48px); letter-spacing: 5px; color: #80BFFF; font-weight: 800; }
.dalil-subtitle { color: #C5D3E5; font-size: 17px; }
section[data-testid="stFileUploader"] { border: 1px dashed #60A5FA88; border-radius: 14px; padding: 10px; }
</style>
<div class="dalil-hero" dir="rtl">
  <div class="dalil-logo">📍</div>
  <div class="dalil-title">دليل DALIL</div>
  <div class="dalil-subtitle">منصتك الذكية لاستكشاف العناوين والمرافق الاجتماعية</div>
</div>
""",
    unsafe_allow_html=True,
)


def load_dataset(uploaded_file):
    """Load a supported spatial dataset, or a CSV containing latitude/longitude."""
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(uploaded_file)
        if frame.empty:
            raise ValueError("الملف لا يحتوي على بيانات.")
        return frame, True

    if suffix not in {".geojson", ".json", ".gpkg", ".zip", ".shp"}:
        raise ValueError("صيغة الملف غير مدعومة. استخدم CSV أو GeoJSON أو GeoPackage أو ZIP للـ Shapefile.")

    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / uploaded_file.name
        file_path.write_bytes(uploaded_file.getvalue())
        frame = gpd.read_file(file_path)
    if frame.empty:
        raise ValueError("الملف لا يحتوي على معالم مكانية.")
    return frame, False


def to_geodataframe(frame, is_csv, latitude_column=None, longitude_column=None):
    if is_csv:
        if not latitude_column or not longitude_column:
            raise ValueError("اختر عمود خط العرض وعمود خط الطول لعرض نقاط CSV على الخريطة.")
        lat = pd.to_numeric(frame[latitude_column], errors="coerce")
        lon = pd.to_numeric(frame[longitude_column], errors="coerce")
        valid = lat.between(-90, 90) & lon.between(-180, 180)
        result = gpd.GeoDataFrame(
            frame.loc[valid].copy(),
            geometry=gpd.points_from_xy(lon[valid], lat[valid]),
            crs="EPSG:4326",
        )
        if result.empty:
            raise ValueError("لم يتم العثور على إحداثيات صحيحة في الأعمدة المختارة.")
        return result

    if not isinstance(frame, gpd.GeoDataFrame) or frame.geometry.name not in frame.columns:
        raise ValueError("لم يتم العثور على عمود هندسي في الملف المكاني.")
    result = frame.copy()
    if result.crs is None:
        result = result.set_crs("EPSG:4326")
    else:
        result = result.to_crs("EPSG:4326")
    result = result.loc[result.geometry.notna() & ~result.geometry.is_empty].copy()
    if result.empty:
        raise ValueError("لا توجد أشكال هندسية صالحة في الملف.")
    return result


def option_for(columns, candidates):
    lowered = {str(column).strip().lower(): column for column in columns}
    for candidate in candidates:
        if candidate in lowered:
            return lowered[candidate]
    return "(بدون)"


def display_map(data, tooltip_columns):
    bounds = data.total_bounds
    center = [(bounds[1] + bounds[3]) / 2, (bounds[0] + bounds[2]) / 2]
    if len(data) == 1 and data.geometry.iloc[0].geom_type == "Point":
        center = [data.geometry.iloc[0].y, data.geometry.iloc[0].x]
        zoom = 13
    else:
        zoom = 12 if len(data) < 10 else 9
    map_view = folium.Map(location=center, zoom_start=zoom, tiles="CartoDB positron", control_scale=True)
    if tooltip_columns:
        fields = [column for column in tooltip_columns if column in data.columns]
        aliases = [f"{column}:" for column in fields]
        tooltip = folium.GeoJsonTooltip(fields=fields, aliases=aliases, sticky=False) if fields else None
    else:
        tooltip = None
    folium.GeoJson(
        json.loads(data.to_json(drop_id=True)),
        name="المرافق والعناوين",
        tooltip=tooltip,
        marker=folium.CircleMarker(radius=6, color="#2563EB", weight=2, fill=True, fill_opacity=.85),
        style_function=lambda feature: {"color": "#2563EB", "weight": 2, "fillColor": "#60A5FA", "fillOpacity": .35},
    ).add_to(map_view)
    folium.LayerControl().add_to(map_view)
    return map_view


with st.sidebar:
    st.markdown("## 🧭 لوحة التحكم")
    st.markdown("حمّل بياناتك المكانية للبدء. تبقى الملفات في جلسة التطبيق فقط.")
    uploaded = st.file_uploader(
        "اختر ملف البيانات",
        type=["csv", "geojson", "json", "gpkg", "zip", "shp"],
        help="يدعم CSV بإحداثيات، GeoJSON، GeoPackage، وملفات Shapefile المضغوطة ZIP.",
    )

if uploaded is None:
    st.info("👈 ارفع ملف CSV أو ملفاً مكانياً من القائمة الجانبية لعرض العناوين والمرافق على الخريطة.")
    st.markdown("### كيف تبدأ؟")
    col_a, col_b, col_c = st.columns(3)
    col_a.markdown("**١. ارفع البيانات**  \nاختر ملف CSV بإحداثيات أو ملفاً مكانياً.")
    col_b.markdown("**٢. حدّد الحقول**  \nاختر أعمدة الاسم والتصنيف والإحداثيات.")
    col_c.markdown("**٣. استكشف الخريطة**  \nابحث وصفِّ النتائج ثم نزّل البيانات المعروضة.")
    st.stop()

try:
    source_frame, is_csv = load_dataset(uploaded)
    st.markdown("### ⚙️ إعداد البيانات")
    if is_csv:
        columns = list(source_frame.columns)
        if not columns:
            st.error("ملف CSV لا يحتوي على أعمدة.")
            st.stop()
        left, middle, right = st.columns(3)
        lat_default = option_for(columns, ["latitude", "lat", "y", "خط العرض"])
        lon_default = option_for(columns, ["longitude", "lon", "lng", "long", "x", "خط الطول"])
        latitude = left.selectbox("عمود خط العرض", ["(بدون)"] + columns, index=(columns.index(lat_default) + 1 if lat_default != "(بدون)" else 0))
        longitude = middle.selectbox("عمود خط الطول", ["(بدون)"] + columns, index=(columns.index(lon_default) + 1 if lon_default != "(بدون)" else 0))
        gdf = to_geodataframe(source_frame, True, None if latitude == "(بدون)" else latitude, None if longitude == "(بدون)" else longitude)
    else:
        gdf = to_geodataframe(source_frame, False)
        columns = [column for column in gdf.columns if column != gdf.geometry.name]
        left, middle, right = st.columns(3)

    columns = [column for column in gdf.columns if column != gdf.geometry.name]
    name_default = option_for(columns, ["name", "facility", "nom", "اسم", "الاسم", "label"])
    category_default = option_for(columns, ["category", "type", "kind", "classification", "تصنيف", "الفئة", "النوع"])
    address_default = option_for(columns, ["address", "adresse", "عنوان", "العنوان"])
    name_field = left.selectbox("حقل الاسم", ["(بدون)"] + columns, index=(columns.index(name_default) + 1 if name_default != "(بدون)" else 0))
    category_field = middle.selectbox("حقل التصنيف", ["(بدون)"] + columns, index=(columns.index(category_default) + 1 if category_default != "(بدون)" else 0))
    address_field = right.selectbox("حقل العنوان", ["(بدون)"] + columns, index=(columns.index(address_default) + 1 if address_default != "(بدون)" else 0))

    st.markdown("### 🔎 البحث والتصفية")
    search_col, category_col = st.columns([2, 1])
    query = search_col.text_input("ابحث بالاسم أو العنوان", placeholder="اكتب كلمة للبحث…")
    filtered = gdf.copy()
    searchable = [field for field in [name_field, address_field] if field != "(بدون)"]
    if query and searchable:
        mask = pd.Series(False, index=filtered.index)
        for field in searchable:
            mask |= filtered[field].astype(str).str.contains(query, case=False, na=False, regex=False)
        filtered = filtered.loc[mask]
    if category_field != "(بدون)":
        categories = sorted(gdf[category_field].dropna().astype(str).unique().tolist())
        selected_categories = category_col.multiselect("التصنيفات", categories, default=categories)
        filtered = filtered.loc[filtered[category_field].astype(str).isin(selected_categories)]
    else:
        category_col.caption("اختر حقل التصنيف لتمكين التصفية حسب الفئة.")

    total_col, shown_col, category_metric_col = st.columns(3)
    total_col.metric("إجمالي السجلات", f"{len(gdf):,}")
    shown_col.metric("النتائج المعروضة", f"{len(filtered):,}")
    category_count = gdf[category_field].nunique() if category_field != "(بدون)" else 0
    category_metric_col.metric("عدد التصنيفات", f"{category_count:,}")

    if filtered.empty:
        st.warning("لا توجد نتائج مطابقة. جرّب تعديل البحث أو التصنيفات.")
    else:
        map_tooltips = [field for field in [name_field, category_field, address_field] if field != "(بدون)"]
        st.markdown("### 🗺️ خريطة المرافق والعناوين")
        st_folium(display_map(filtered, map_tooltips), use_container_width=True, height=560, returned_objects=[])

        with st.expander("عرض جدول البيانات"):
            visible_columns = [column for column in filtered.columns if column != filtered.geometry.name]
            st.dataframe(filtered[visible_columns], use_container_width=True, hide_index=True)

        geojson = filtered.to_json(drop_id=True).encode("utf-8")
        st.download_button(
            "⬇️ تنزيل النتائج بصيغة GeoJSON",
            data=geojson,
            file_name="dalil_results.geojson",
            mime="application/geo+json",
        )

except Exception as error:
    st.error(f"تعذر تحميل البيانات أو عرضها: {error}")
    st.caption("تحقق من صيغة الملف ومن اختيار أعمدة الإحداثيات الصحيحة في ملفات CSV.")
