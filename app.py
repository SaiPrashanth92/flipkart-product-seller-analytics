from urllib.parse import quote_plus
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sqlalchemy import create_engine, text
import streamlit as st
from streamlit_option_menu import option_menu

st.set_page_config(
    page_title="Flipkart Product & Seller Analytics",
    page_icon="🛒",
    layout="wide",
)

DB_USER = "flipkart_user"
DB_PASSWORD = quote_plus("Flipkart@2026!")
DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "flipkart_analytics"


@st.cache_resource
def get_engine():
    url = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(url, pool_pre_ping=True)


engine = get_engine()


@st.cache_data(ttl=60)
def load_products_data() -> pd.DataFrame:
    query = """
    SELECT
        product_id,
        product_name,
        category,
        sub_category,
        brand,
        retail_price,
        discount_price,
        discount_percentage,
        discount_amount,
        price_difference,
        rating,
        num_reviews,
        seller_name,
        stock_status,
        rating_category
    FROM flipkart_other_products
    """
    df = pd.read_sql(text(query), con=engine)
    for col in [
        "retail_price",
        "discount_price",
        "discount_percentage",
        "discount_amount",
        "price_difference",
        "rating",
        "num_reviews",
    ]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


with st.sidebar:
    st.title("🛒 Flipkart Analytics")
    selected_page = option_menu(
        menu_title="Navigation",
        options=[
            "Overview & KPIs",
            "Catalog & Sellers",
            "CRUD Operations",
            "SQL Query Explorer",
        ],
        icons=["speedometer2", "bar-chart-line", "pencil-square", "terminal"],
        default_index=0,
    )

try:
    df_all = load_products_data()
except Exception as exc:
    st.error(f"Could not connect to MySQL (`{DB_NAME}`): {exc}")
    st.stop()

with st.sidebar:
    st.divider()
    st.subheader("Global Filters")

    categories = sorted(df_all["category"].dropna().unique().tolist())
    selected_categories = st.multiselect(
        "Category", options=categories, default=categories
    )

    subcat_pool = df_all[
        df_all["category"].isin(
            selected_categories if selected_categories else categories
        )
    ]
    subcategories = sorted(subcat_pool["sub_category"].dropna().unique().tolist())
    selected_subcats = st.multiselect(
        "Sub-Category", options=subcategories, default=subcategories
    )

    brands = sorted(df_all["brand"].dropna().unique().tolist())
    selected_brands = st.multiselect("Brand", options=brands, default=[])

    sellers = sorted(df_all["seller_name"].dropna().unique().tolist())
    selected_sellers = st.multiselect("Seller", options=sellers, default=[])

    stocks = sorted(df_all["stock_status"].dropna().unique().tolist())
    selected_stocks = st.multiselect("Stock Status", options=stocks, default=[])

    min_r = float(df_all["rating"].min()) if not df_all.empty else 0.0
    max_r = float(df_all["rating"].max()) if not df_all.empty else 5.0
    rating_range = st.slider(
        "Rating Range",
        min_value=round(min_r, 1),
        max_value=round(max_r, 1),
        value=(round(min_r, 1), round(max_r, 1)),
        step=0.1,
    )

df = df_all.copy()
if selected_categories:
    df = df[df["category"].isin(selected_categories)]
if selected_subcats:
    df = df[df["sub_category"].isin(selected_subcats)]
if selected_brands:
    df = df[df["brand"].isin(selected_brands)]
if selected_sellers:
    df = df[df["seller_name"].isin(selected_sellers)]
if selected_stocks:
    df = df[df["stock_status"].isin(selected_stocks)]
df = df[df["rating"].between(rating_range[0], rating_range[1], inclusive="both")]

if selected_page == "Overview & KPIs":
    st.title("📊 Flipkart Catalog Overview & KPIs")
    st.caption(
        f"Showing **{len(df):,}** of **{len(df_all):,}** listings from "
        f"`{DB_NAME}.flipkart_other_products`"
    )

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Listings", f"{len(df):,}")
    c2.metric("Avg Retail Price", f"₹{df['retail_price'].mean():,.2f}")
    c3.metric("Avg Discount Price", f"₹{df['discount_price'].mean():,.2f}")
    c4.metric("Avg Discount %", f"{df['discount_percentage'].mean():.2f}%")
    c5.metric("Avg Rating", f"{df['rating'].mean():.2f} / 5.0")

    st.divider()

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Listings by Category")
        cat_counts = (
            df.groupby("category", as_index=False)
            .size()
            .rename(columns={"size": "listings"})
            .sort_values("listings", ascending=False)
        )
        fig, ax = plt.subplots(figsize=(6, 4))
        sns.barplot(data=cat_counts, x="category", y="listings", ax=ax)
        ax.set_xlabel("Category")
        ax.set_ylabel("Number of Listings")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    with col_right:
        st.subheader("Average Discount % by Category")
        cat_disc = (
            df.groupby("category", as_index=False)["discount_percentage"]
            .mean()
            .sort_values("discount_percentage", ascending=False)
        )
        fig, ax = plt.subplots(figsize=(6, 4))
        sns.barplot(data=cat_disc, x="category", y="discount_percentage", ax=ax)
        ax.set_xlabel("Category")
        ax.set_ylabel("Avg Discount (%)")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    st.subheader("Filtered Product Preview (Top 100)")
    st.dataframe(
        df[
            [
                "product_id",
                "product_name",
                "category",
                "sub_category",
                "brand",
                "retail_price",
                "discount_price",
                "discount_percentage",
                "rating",
                "num_reviews",
                "seller_name",
                "stock_status",
            ]
        ].head(100),
        use_container_width=True,
    )

elif selected_page == "Catalog & Sellers":
    st.title("🏷️ Category & Seller Performance")

    st.subheader("Listings by Category & Sub-Category")
    subcat_summary = (
        df.groupby(["category", "sub_category"], as_index=False)
        .agg(
            listings=("product_id", "count"),
            avg_retail_price=("retail_price", "mean"),
            avg_discount_pct=("discount_percentage", "mean"),
            avg_rating=("rating", "mean"),
        )
        .sort_values(["category", "listings"], ascending=[True, False])
    )
    st.dataframe(subcat_summary.round(2), use_container_width=True)

    st.subheader("Seller Comparison (Avg Rating & Total Reviews)")
    seller_summary = (
        df.groupby("seller_name", as_index=False)
        .agg(
            listings=("product_id", "count"),
            avg_rating=("rating", "mean"),
            total_reviews=("num_reviews", "sum"),
        )
        .sort_values("total_reviews", ascending=False)
    )
    st.dataframe(seller_summary.round(2), use_container_width=True)

    fig, ax = plt.subplots(figsize=(8, 4))
    sns.barplot(
        data=seller_summary, x="total_reviews", y="seller_name", orient="h", ax=ax
    )
    ax.set_xlabel("Total Customer Reviews")
    ax.set_ylabel("Seller Name")
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

elif selected_page == "CRUD Operations":
    st.title("🛠️ CRUD Operations (`flipkart_other_products`)")

    crud_tab1, crud_tab2, crud_tab3, crud_tab4 = st.tabs(
        ["Read / Search", "Create Product", "Update Product", "Delete Product"]
    )

    with crud_tab1:
        search_term = st.text_input("Search by Product Name or Brand")
        read_df = df_all.copy()
        if search_term.strip():
            mask = read_df["product_name"].str.contains(
                search_term, case=False, na=False
            ) | read_df["brand"].str.contains(search_term, case=False, na=False)
            read_df = read_df[mask]
        st.dataframe(read_df.head(100), use_container_width=True)

    with crud_tab2:
        with st.form("create_product_form"):
            next_id = (
                int(df_all["product_id"].max()) + 1 if not df_all.empty else 100001
            )
            p_id = st.number_input("Product ID", value=next_id, step=1)
            p_name = st.text_input(
                "Product Name", value="Sample Wireless Headphones (Demo)"
            )
            p_cat = st.selectbox("Category", options=categories)
            p_subcat = st.text_input("Sub-Category", value="Audio")
            p_brand = st.text_input("Brand", value="Sony")
            p_retail = st.number_input(
                "Retail Price", min_value=0.0, value=5000.0, step=50.0
            )
            p_disc = st.number_input(
                "Discount Price", min_value=0.0, value=3500.0, step=50.0
            )
            p_rating = st.slider(
                "Rating", min_value=0.0, max_value=5.0, value=4.2, step=0.1
            )
            p_reviews = st.number_input(
                "Number of Reviews", min_value=0, value=120, step=10
            )
            p_seller = st.text_input("Seller Name", value="SuperComNet")
            p_stock = st.selectbox(
                "Stock Status",
                options=["In Stock", "Limited Stock", "Out of Stock"],
                index=0,
            )
            submitted = st.form_submit_button("Insert Product")

        if submitted:
            disc_amt = round(p_retail - p_disc, 2)
            disc_pct = (
                round((disc_amt / p_retail) * 100, 2) if p_retail > 0 else 0.0
            )
            r_cat = (
                "High"
                if p_rating >= 4.0
                else ("Medium" if p_rating >= 3.0 else "Low")
            )

            insert_sql = text(
                """
                INSERT INTO flipkart_other_products (
                    product_id, product_name, category, sub_category, brand,
                    retail_price, discount_price, discount_percentage,
                    discount_amount, price_difference, rating, num_reviews,
                    seller_name, stock_status, rating_category
                ) VALUES (
                    :pid, :pname, :pcat, :psubcat, :pbrand,
                    :pretail, :pdisc, :dpct,
                    :damt, :pdiff, :prating, :previews,
                    :pseller, :pstock, :rcat
                )
                """
            )
            try:
                with engine.begin() as conn:
                    conn.execute(
                        insert_sql,
                        {
                            "pid": int(p_id),
                            "pname": p_name.strip(),
                            "pcat": p_cat,
                            "psubcat": p_subcat.strip(),
                            "pbrand": p_brand.strip(),
                            "pretail": float(p_retail),
                            "pdisc": float(p_disc),
                            "dpct": float(disc_pct),
                            "damt": float(disc_amt),
                            "pdiff": float(disc_amt),
                            "prating": float(p_rating),
                            "previews": int(p_reviews),
                            "pseller": p_seller.strip(),
                            "pstock": p_stock,
                            "rcat": r_cat,
                        },
                    )
                load_products_data.clear()
                st.success(f"Inserted product ID `{int(p_id)}` into MySQL.")
            except Exception as exc:
                st.error(f"Insert failed: {exc}")

    with crud_tab3:
        with st.form("update_product_form"):
            u_id = st.number_input("Target Product ID to Update", min_value=1, step=1)
            u_disc_price = st.number_input(
                "New Discount Price", min_value=0.0, value=2999.0, step=50.0
            )
            u_rating = st.slider(
                "New Rating", min_value=0.0, max_value=5.0, value=4.3, step=0.1
            )
            u_stock = st.selectbox(
                "New Stock Status",
                options=["In Stock", "Limited Stock", "Out of Stock"],
                index=0,
            )
            u_submit = st.form_submit_button("Update Product")

        if u_submit:
            r_cat = (
                "High"
                if u_rating >= 4.0
                else ("Medium" if u_rating >= 3.0 else "Low")
            )
            update_sql = text(
                """
                UPDATE flipkart_other_products
                SET
                    discount_price = :disc_price,
                    discount_amount = ROUND(retail_price - :disc_price, 2),
                    price_difference = ROUND(retail_price - :disc_price, 2),
                    discount_percentage = CASE
                        WHEN retail_price > 0 THEN ROUND(((retail_price - :disc_price) / retail_price) * 100, 2)
                        ELSE 0
                    END,
                    rating = :rating,
                    rating_category = :rcat,
                    stock_status = :stock
                WHERE product_id = :pid
                """
            )
            try:
                with engine.begin() as conn:
                    res = conn.execute(
                        update_sql,
                        {
                            "disc_price": float(u_disc_price),
                            "rating": float(u_rating),
                            "rcat": r_cat,
                            "stock": u_stock,
                            "pid": int(u_id),
                        },
                    )
                load_products_data.clear()
                if res.rowcount > 0:
                    st.success(f"Updated product ID `{int(u_id)}`.")
                else:
                    st.warning(f"No product found with ID `{int(u_id)}`.")
            except Exception as exc:
                st.error(f"Update failed: {exc}")

    with crud_tab4:
        with st.form("delete_product_form"):
            d_id = st.number_input("Target Product ID to Delete", min_value=1, step=1)
            confirm_del = st.checkbox("Confirm permanent deletion from MySQL")
            d_submit = st.form_submit_button("Delete Product")

        if d_submit:
            if not confirm_del:
                st.warning("Please check the confirmation box before deleting.")
            else:
                try:
                    with engine.begin() as conn:
                        res = conn.execute(
                            text(
                                "DELETE FROM flipkart_other_products WHERE product_id = :pid"
                            ),
                            {"pid": int(d_id)},
                        )
                    load_products_data.clear()
                    if res.rowcount > 0:
                        st.success(f"Deleted product ID `{int(d_id)}`.")
                    else:
                        st.warning(f"No product found with ID `{int(d_id)}`.")
                except Exception as exc:
                    st.error(f"Delete failed: {exc}")

elif selected_page == "SQL Query Explorer":
    st.title("🧮 SQL Query Explorer")

    preset_queries = {
        "Q1: Total Listings & Avg Rating": (
            "SELECT COUNT(*) AS total_listings, ROUND(AVG(rating), 2) AS "
            "avg_customer_rating FROM flipkart_other_products;"
        ),
        "Q6: Listings by Category & Sub-Category": (
            "SELECT category, sub_category, COUNT(*) AS listing_count FROM "
            "flipkart_other_products GROUP BY category, sub_category ORDER BY "
            "category, listing_count DESC;"
        ),
        "Q7: Avg Discount % by Category": (
            "SELECT category, COUNT(*) AS total_listings, "
            "ROUND(AVG(discount_percentage), 2) AS avg_discount_pct FROM "
            "flipkart_other_products GROUP BY category ORDER BY avg_discount_pct DESC;"
        ),
        "Q10: Top 10 Highest Discount % Products": (
            "SELECT product_id, product_name, category, brand, retail_price, "
            "discount_price, discount_percentage FROM flipkart_other_products "
            "ORDER BY discount_percentage DESC LIMIT 10;"
        ),
        "Q11: Seller Avg Rating & Total Reviews": (
            "SELECT seller_name, COUNT(*) AS total_listings, "
            "ROUND(AVG(rating), 2) AS avg_product_rating, SUM(num_reviews) AS "
            "total_reviews FROM flipkart_other_products GROUP BY seller_name "
            "ORDER BY total_reviews DESC;"
        ),
        "Q13: Above-Avg Discount Price (Subquery)": (
            "SELECT product_id, product_name, category, brand, discount_price "
            "FROM flipkart_other_products WHERE discount_price > (SELECT "
            "AVG(discount_price) FROM flipkart_other_products) ORDER BY "
            "discount_price DESC LIMIT 100;"
        ),
    }

    selected_preset = st.selectbox(
        "Choose a Sample Business Query", list(preset_queries.keys())
    )
    sql_input = st.text_area(
        "SQL Query", value=preset_queries[selected_preset], height=140
    )

    if st.button("Run Query"):
        cleaned_sql = sql_input.strip().rstrip(";").lstrip()
        first_word = cleaned_sql.split()[0].upper() if cleaned_sql else ""
        if first_word not in {"SELECT", "WITH", "SHOW", "DESCRIBE", "EXPLAIN"}:
            st.error(
                "For safety in SQL Query Explorer, only read queries (`SELECT`, `WITH`, "
                "`SHOW`, `DESCRIBE`, `EXPLAIN`) are allowed here. Use the **CRUD "
                "Operations** page for writes."
            )
        else:
            try:
                result_df = pd.read_sql(text(sql_input), con=engine)
                st.success(f"Returned **{len(result_df):,}** rows.")
                st.dataframe(result_df, use_container_width=True)
                csv_bytes = result_df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="Download Result as CSV",
                    data=csv_bytes,
                    file_name="query_results.csv",
                    mime="text/csv",
                )
            except Exception as exc:
                st.error(f"Query execution error: {exc}")

#sed -i '/^streamlit run /d' /home/sai-prashanth/Guvi/app.py
#streamlit run /home/sai-prashanth/Guvi/app.py
