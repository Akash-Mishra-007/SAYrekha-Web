import streamlit as st

# Register both pages explicitly.
home_page = st.Page(
    "home_page.py",
    title="Home",
    icon="🏠",
    default=True,
)

optimizer_page = st.Page(
    "pages/1_Optimizer.py",
    title="Optimizer",
    icon="📐",
)

# Hide Streamlit's built-in navigation; use the app's own buttons.
navigation = st.navigation(
    [home_page, optimizer_page],
    position="hidden",
)

navigation.run()
