# modules/recruiter.py
import streamlit as st
import os
import json
import pandas as pd
from datetime import datetime
from .utils import initialize_llm, get_resume_analysis_chain, extract_text_from_pdf, find_matching_skills

# Initialize session state for storing candidates
if 'candidates' not in st.session_state:
    st.session_state.candidates = []
if 'skills_applied' not in st.session_state:
    st.session_state.skills_applied = False

def save_to_csv():
    """Convert candidates data to CSV and return the CSV string."""
    if not st.session_state.candidates:
        return None
    
    # Flatten the data for CSV
    rows = []
    for candidate in st.session_state.candidates:
        row = {
            "Name": candidate.get("candidate_name", ""),
            "Email": candidate.get("email", ""),
            "Phone": candidate.get("phone", ""),
            "LinkedIn": candidate.get("linkedin", ""),
            "Experience_Rating": candidate.get("experience_rating", 0),
            "Matched_Skills": ", ".join([m["required"] for m in candidate.get("matched_skills", [])]),
            "Missing_Skills": ", ".join(candidate.get("missing_skills", [])),
            "Analysis_Date": candidate.get("analysis_date", "")
        }
        rows.append(row)
    
    df = pd.DataFrame(rows)
    return df.to_csv(index=False)

def show_recruiter_dashboard():
    st.set_page_config(layout="wide")
    st.title("📋 AI-Powered Resume Analyzer")
    
    # Sidebar for required skills
    st.sidebar.header("🔍 Required Skills")
    required_skills = st.sidebar.text_area(
        "Enter required skills (comma-separated):",
        "Python, Machine Learning, Data Analysis, SQL, Communication",
        height=150,
        help="List the skills you're looking for, separated by commas",
        key="skills_input"
    )
    
    # Process required skills
    required_skills_list = [skill.strip() for skill in required_skills.split(",") if skill.strip()]
    
    # Add Apply button
    if st.sidebar.button("✨ Apply Skills", use_container_width=True, type="primary"):
        st.session_state.skills_applied = True
        st.sidebar.success("✅ Skills applied successfully!")
    
    # Add some spacing
    st.sidebar.markdown("---")
    
    # Show current skills
    if st.session_state.skills_applied and required_skills_list:
        st.sidebar.markdown("**Current Skills:**")
        for skill in required_skills_list:
            st.sidebar.markdown(f"- {skill}")
    
    # Main content area
    st.header("Upload Resume")
    
    # File uploader
    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type="pdf",
        accept_multiple_files=False,
        help="Upload the candidate's resume in PDF format"
    )
    
    # Process uploaded file
    if uploaded_file is not None and required_skills_list and st.session_state.skills_applied:
        with st.spinner("Analyzing resume..."):
            try:
                # Create uploads directory if it doesn't exist
                os.makedirs("uploads", exist_ok=True)
                
                # Save the uploaded file
                file_path = os.path.join("uploads", uploaded_file.name)
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                # Extract text from PDF
                resume_text = extract_text_from_pdf(file_path)
                
                if resume_text:
                    # Initialize LLM
                    llm = initialize_llm()
                    
                    if llm:
                        # Get analysis chain
                        analysis_chain = get_resume_analysis_chain(llm)
                        
                        # Process the resume
                        result = analysis_chain["chain"].invoke({"resume": resume_text})
                        
                        # Store resume text for display
                        result["resume_text"] = resume_text
                        
                        # Perform semantic skill matching
                        candidate_skills = result.get("skills", [])
                        matched_skills, missing_skills = find_matching_skills(
                            candidate_skills, 
                            required_skills_list
                        )
                        
                        # Calculate match percentage
                        match_percentage = int((len(matched_skills) / len(required_skills_list)) * 100) if required_skills_list else 0
                        
                        # Add additional analysis data
                        result.update({
                            "matched_skills": matched_skills,
                            "missing_skills": missing_skills,
                            "match_percentage": match_percentage,
                            "analysis_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "resume_file": uploaded_file.name
                        })
                        
                        # Add to candidates list if not already present
                        candidate_exists = any(
                            c.get("email") == result.get("email") and c.get("email") is not None
                            for c in st.session_state.candidates
                        )
                        
                        if not candidate_exists:
                            st.session_state.candidates.append(result)
                            st.success("✅ Analysis complete! Candidate added to the list.")
                        else:
                            st.warning("ℹ️ This candidate has already been analyzed.")
                        
                        # Display results
                        display_analysis_result(result, required_skills_list)
                        
                    else:
                        st.error("❌ Failed to initialize the language model. Please ensure Ollama is running.")
                else:
                    st.error("❌ Failed to extract text from the PDF. The file might be corrupted or protected.")
            
            except Exception as e:
                st.error(f"❌ An error occurred: {str(e)}")
    elif uploaded_file and not st.session_state.skills_applied:
        st.warning("⚠️ Please click 'Apply Skills' after entering required skills.")
    elif uploaded_file and not required_skills_list:
        st.warning("⚠️ Please enter at least one required skill.")
    
    # Display all analyzed candidates in a table
    if st.session_state.candidates:
        st.header("📊 Analyzed Candidates")
        
        # Create a summary table
        summary_data = []
        for i, candidate in enumerate(st.session_state.candidates):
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

def display_analysis_result(result, required_skills):
    """Display the analysis result in a user-friendly format."""
    st.subheader("📋 Analysis Results")
    
    # Create columns for better layout
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 👤 Candidate Details")
        st.markdown(f"**Name:** {result.get('candidate_name', 'Not found')}")
        st.markdown(f"**Email:** {result.get('email', 'Not found')}")
        st.markdown(f"**Phone:** {result.get('phone', 'Not found')}")
        st.markdown(f"**LinkedIn:** {result.get('linkedin', 'Not found') or 'Not provided'}")
        
        # Experience rating with visual indicator
        exp_rating = result.get("experience_rating", 0)
        st.markdown(f"### 📊 Experience Rating: {exp_rating}/10")
        st.progress(min(int(exp_rating) * 10, 100) / 100)
    
    with col2:
        st.markdown("### 🎯 Skills Match")
        
        # Match percentage
        match_percent = result.get("match_percentage", 0)
        if match_percent >= 70:
            st.success(f"✅ {match_percent}% Match")
        elif match_percent >= 40:
            st.warning(f"⚠️ {match_percent}% Match")
        else:
            st.error(f"❌ {match_percent}% Match")
        
        # Matched skills with scores
        matched_skills = result.get("matched_skills", [])
        if matched_skills:
            st.markdown("**Matched Skills:**")
            for match in matched_skills:
                st.markdown(f"- {match['required']} (Similar to: {match['matched']}, Score: {match['score']:.2f})")
        else:
            st.info("No matching skills found")
        
        # Missing skills
        missing_skills = result.get("missing_skills", [])
        if missing_skills:
            st.markdown("**Skills Not Found:**")
            for skill in missing_skills:
                st.markdown(f"- {skill}")
    
    # Extracted text expander
    with st.expander("📝 View Extracted Resume Text"):
        st.text_area("Resume Text", result.get("resume_text", ""), height=300, label_visibility="collapsed")