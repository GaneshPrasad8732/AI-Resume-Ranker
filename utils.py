# modules/utils.py
import os
import PyPDF2
import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.llms import Ollama
from langchain_core.output_parsers import StrOutputParser

# Initialize sentence transformer for semantic matching
model = SentenceTransformer('all-MiniLM-L6-v2')

def calculate_similarity(skill1, skill2):
    """Calculate semantic similarity between two skills using sentence transformers."""
    embedding1 = model.encode([skill1])
    embedding2 = model.encode([skill2])
    return cosine_similarity(embedding1, embedding2)[0][0]

def find_matching_skills(candidate_skills, required_skills, threshold=0.5):
    """Find matching skills using semantic similarity."""
    matches = []
    missing = required_skills.copy()
    
    for req_skill in required_skills:
        best_match = None
        best_score = threshold
        
        for cand_skill in candidate_skills:
            score = calculate_similarity(req_skill.lower(), cand_skill.lower())
            if score > best_score:
                best_score = score
                best_match = cand_skill
        
        if best_match:
            matches.append({
                "required": req_skill,
                "matched": best_match,
                "score": round(best_score, 2)
            })
            if req_skill in missing:
                missing.remove(req_skill)
    
    return matches, missing

def initialize_llm():
    """Initialize the Ollama LLM with TinyLlama model."""
    try:
        llm = Ollama(
            model="tinyllama",
            base_url="http://localhost:11434",
            temperature=0.1,
            num_ctx=2048,
            num_thread=2
        )
        return llm
    except Exception as e:
        print(f"❌ Error initializing LLM: {str(e)}")
        return None

def extract_text_from_pdf(file_path):
    """Extract text from PDF file with error handling."""
    try:
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = "".join([page.extract_text() for page in reader.pages])
            return text
    except Exception as e:
        print(f"Error reading PDF: {str(e)}")
        return ""

def get_resume_analysis_chain(llm):
    """
    Create a resume analysis chain that:
    - Extracts candidate details
    - Rates experience based on projects
    - Extracts skills for semantic matching
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an AI resume analyzer. Extract information from the resume.
         Be precise and return only valid JSON. If information is not found, use null."""),
        ("human", """
Analyze this resume and provide the following details in JSON format:

Resume:
{resume}

Extract these details:
{{
  "candidate_name": "Full Name",
  "email": "email@example.com",
  "phone": "+1234567890",
  "linkedin": "linkedin.com/in/username",
  "experience_rating": 0-10,  // Based on projects and practical work
  "skills": ["skill1", "skill2", "skill3"]  // All skills mentioned in the resume
}}

Rules:
1. Experience rating: 0 (no experience) to 10 (expert level)
2. Include ALL skills mentioned in the resume
3. Include only the JSON object in your response
""")
    ])

    def parse_json_output(text):
        """Parse the JSON output from the LLM and add semantic matching."""
        try:
            # Clean the response and extract JSON
            text = text.strip()
            start = text.find('{')
            end = text.rfind('}') + 1
            if start == -1 or end == 0:
                raise ValueError("No JSON object found in response")
            
            result = json.loads(text[start:end])
            
            # Add default values if missing
            result.setdefault("skills", [])
            result.setdefault("experience_rating", 0)
            
            return result
            
        except Exception as e:
            print(f"Error parsing JSON: {str(e)}")
            return {
                "candidate_name": None,
                "email": None,
                "phone": None,
                "linkedin": None,
                "experience_rating": 0,
                "skills": []
            }

    return {
        "prompt": prompt,
        "chain": prompt | llm | StrOutputParser() | parse_json_output
    }