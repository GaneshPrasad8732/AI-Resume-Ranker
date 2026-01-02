# modules/admin.py
import streamlit as st
import pandas as pd
from .recruiter import save_to_csv

def show_admin_dashboard():
    st.title("👨‍💼 Admin Dashboard")
    
    if 'candidates' in st.session_state and st.session_state.candidates:
        st.success(f"✅ {len(st.session_state.candidates)} candidates analyzed")
        
        # Create a summary table
        summary_data = []
        for candidate in st.session_state.candidates:
            summary_data.append({
                "Name": candidate.get("candidate_name", "N/A"),
                "Email": candidate.get("email", "N/A"),
                "Experience": candidate.get("experience_rating", 0),
                "Match %": candidate.get("match_percentage", 0),
                "Matched Skills": len(candidate.get("matched_skills", [])),
                "Missing Skills": len(candidate.get("missing_skills", [])),
                "Date": candidate.get("analysis_date", "N/A")
            })
        
        if summary_data:
            df = pd.DataFrame(summary_data)
            st.dataframe(df, use_container_width=True)
            
            # Add download button
            csv = save_to_csv()
            if csv:
                st.download_button(
                    label="📥 Download as CSV",
                    data=csv,
                    file_name="candidates_analysis.csv",
                    mime="text/csv"
                )
    else:
        st.info("No candidates analyzed yet. Please analyze some resumes from the Recruiter page.")