# app.py
import streamlit as st
from modules.recruiter import show_recruiter_dashboard
from modules.admin import show_admin_dashboard

# Page configuration
st.set_page_config(
    page_title="Resume Analyzer",
    page_icon="📄",
    layout="wide"
)

# Sidebar navigation
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Recruiter", "Admin"])

# Check for admin access (in a real app, implement proper authentication)
is_admin = st.sidebar.checkbox("Admin Mode")

# Display the selected page
if page == "Recruiter":
    show_recruiter_dashboard()
elif page == "Admin" and is_admin:
    show_admin_dashboard()
elif page == "Admin" and not is_admin:
    st.error("🔒 Admin access required. Please enable Admin Mode in the sidebar.")
else:
    st.warning("Please select a page from the sidebar.")

# Add some custom CSS
st.markdown("""
<style>
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)