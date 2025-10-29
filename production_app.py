import streamlit as st
import pandas as pd

# -----------------------------------------------------------
# دالة الحسابات الأساسية
# -----------------------------------------------------------

def calculate_production(df_files, raw_materials_used):
    """
    تجري عمليات التجميع والحساب اللازمة لتقدير الإنتاج المتوقع.
    """
    if df_files.empty:
        return pd.DataFrame(), "يرجى إدخال بيانات الملفات أولاً."

    # 1. التجميع حسب الخامة/الموديل
    df_grouped = df_files.groupby("خامة_موديل").agg(
        اجمالي_اجزاء_الشنطة=('اجزاء_الشنطة', 'sum'),
        اجمالي_طول_المجموعة_متر=('طول_الملف_متر', 'sum')
    ).reset_index()

    # 2. دمج إجمالي الخامة المستخدمة
    # نستخدم Series Map لربط الخامات المستخدمة
    df_grouped['الخامة_المستخدمة_متر'] = df_grouped['خامة_موديل'].map(raw_materials_used)
    
    # ملء القيم المفقودة (إذا لم يتم إدخال كمية لموديل معين) بصفر
    df_grouped['الخامة_المستخدمة_متر'] = df_grouped['الخامة_المستخدمة_متر'].fillna(0)

    # 3. حساب إنتاجية المتر الواحد (شنطة / متر)
    # تجنب القسمة على صفر
    df_grouped['انتاجية_المتر_الواحد'] = df_grouped.apply(
        lambda row: row['اجمالي_اجزاء_الشنطة'] / row['اجمالي_طول_المجموعة_متر'] 
        if row['اجمالي_طول_المجموعة_متر'] > 0 else 0, 
        axis=1
    )

    # 4. حساب العدد المتوقع للشنط
    df_grouped['العدد_المتوقع_للشنط'] = (
        df_grouped['الخامة_المستخدمة_متر'] * df_grouped['انتاجية_المتر_الواحد']
    )

    # اختيار الأعمدة النهائية المطلوبة وتنسيقها
    final_results = df_grouped[[
        'خامة_موديل', 
        'الخامة_المستخدمة_متر', 
        'اجمالي_طول_المجموعة_متر', 
        'انتاجية_المتر_الواحد', 
        'العدد_المتوقع_للشنط'
    ]]
    
    # تنسيق الأرقام العشرية للعرض
    final_results = final_results.round(2)
    
    return final_results, None

# -----------------------------------------------------------
# إعداد واجهة Streamlit
# -----------------------------------------------------------

st.set_page_config(page_title="حاسبة إنتاجية القص بالليزر", layout="wide")
st.title("✂️ حاسبة إنتاجية القص بالليزر")
st.markdown("أدخل تفاصيل ملفات القص والخامات المستهلكة لتقدير العدد الكلي للشنط المنتجة.")

# -----------------------------------
# القسم الأول: إدخال بيانات الملفات (البيانات الثابتة)
# -----------------------------------
st.header("1. 📐 بيانات ملفات القص لكل موديل (البترون)")
st.caption("أدخل كل ملف على سطر منفصل. الأجزاء هي ما يمثله هذا الملف من شنطة كاملة.")

# مثال مبدئي للمساعدة في الإدخال
sample_data = {
    "خامة_موديل": ["جلد صناعي - A", "بطانة - B", "بطانة - B"],
    "رقم_الملف": [1, 1, 2],
    "طول_الملف_متر": [0.8, 0.4, 0.7],
    "اجزاء_الشنطة": [1.0, 0.5, 0.5]
}
sample_df = pd.DataFrame(sample_data)

# استخدام st.data_editor لإدخال/تعديل البيانات في شكل جدول
df_files_input = st.data_editor(
    sample_df,
    num_rows="dynamic",
    column_config={
        "خامة_موديل": st.column_config.TextColumn("اسم الخامة/الموديل"),
        "رقم_الملف": st.column_config.NumberColumn("رقم الملف"),
        "طول_الملف_متر": st.column_config.NumberColumn("طول الملف (متر)"),
        "اجزاء_الشنطة": st.column_config.NumberColumn("أجزاء الشنطة المنتجة", help="مثال: 1.0 لشنطة كاملة، 0.5 لنصف شنطة"),
    },
    key="files_data"
)

# -----------------------------------
# القسم الثاني: إدخال الخامات المستخدمة (البيانات المتغيرة)
# -----------------------------------
st.header("2. 🧺 إجمالي الأمتار التي تم قصها")
st.caption("أدخل إجمالي الأمتار التي استخدمتها لكل خامة.")

# استخراج قائمة الخامات الفريدة من الإدخال
unique_materials = df_files_input["خامة_موديل"].unique().tolist()
raw_materials_used = {}

col1, col2 = st.columns(2)
for i, material in enumerate(unique_materials):
    # إنشاء حقول إدخال ديناميكية لكل خامة فريدة
    if i % 2 == 0:
        with col1:
            raw_materials_used[material] = st.number_input(
                f"كمية {material} المستخدمة (متر):",
                min_value=0.0,
                value=0.0,
                step=0.1,
                key=f"material_{i}"
            )
    else:
        with col2:
            raw_materials_used[material] = st.number_input(
                f"كمية {material} المستخدمة (متر):",
                min_value=0.0,
                value=0.0,
                step=0.1,
                key=f"material_{i}"
            )

# -----------------------------------
# القسم الثالث: عرض النتائج
# -----------------------------------
st.header("3. ✨ النتائج النهائية")

if st.button("احسب الإنتاج المتوقع"):
    results_df, error = calculate_production(df_files_input, raw_materials_used)
    
    if error:
        st.error(error)
    elif not results_df.empty:
        st.subheader("تقدير العدد المتوقع للشنط لكل خامة:")
        st.dataframe(results_df, use_container_width=True, hide_index=True)
        
        # عرض المجموع الكلي للشنط
        total_bags = results_df['العدد_المتوقع_للشنط'].sum()
        st.success(f"**✅ إجمالي عدد الشنط المتوقعة من كل الخامات: {total_bags:.2f} شنطة**")
