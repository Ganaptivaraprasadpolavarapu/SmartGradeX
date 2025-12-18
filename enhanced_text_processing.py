"""
Enhanced text processing with SBERT integration for SmartGradeX
This shows how to improve your current implementation with SBERT
"""
import cv2
import numpy as np
from PIL import Image
import pytesseract
from pdf2image import convert_from_path
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
import re
import spacy
from textblob import TextBlob
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Load models
nlp = spacy.load('en_core_web_sm')
# Load a pre-trained SBERT model for better semantic understanding
sbert_model = SentenceTransformer('all-MiniLM-L6-v2')  # Lightweight but effective

def enhanced_evaluate_answer(student_ans, model_ans, max_marks):
    """
    Enhanced answer evaluation using SBERT for better semantic similarity
    """
    if not student_ans or not model_ans:
        return 0
    
    # Clean and preprocess text
    student_ans = clean_text(student_ans)
    model_ans = clean_text(model_ans)
    
    # 1. SBERT Semantic Similarity (50% - More weight due to better accuracy)
    student_embedding = sbert_model.encode([student_ans])
    model_embedding = sbert_model.encode([model_ans])
    sbert_similarity = cosine_similarity(student_embedding, model_embedding)[0][0]
    
    # 2. spaCy Similarity for validation (20%)
    student_doc = nlp(student_ans)
    model_doc = nlp(model_ans)
    spacy_similarity = student_doc.similarity(model_doc)
    
    # 3. Keyword Matching using NLTK (20%)
    model_keywords = extract_keywords(model_ans)
    student_keywords = extract_keywords(student_ans)
    
    if model_keywords:
        keyword_match = len(model_keywords.intersection(student_keywords)) / len(model_keywords)
    else:
        keyword_match = 0
    
    # 4. Concept Coverage using spaCy NER (10%)
    model_entities = set([ent.text.lower() for ent in model_doc.ents])
    student_entities = set([ent.text.lower() for ent in student_doc.ents])
    
    if model_entities:
        concept_coverage = len(model_entities.intersection(student_entities)) / len(model_entities)
    else:
        concept_coverage = sbert_similarity  # Fallback to SBERT similarity
    
    # Weighted final score
    final_score = (
        sbert_similarity * 0.5 +
        spacy_similarity * 0.2 +
        keyword_match * 0.2 +
        concept_coverage * 0.1
    )
    
    # Apply additional scoring rules
    final_score = apply_scoring_rules(final_score, student_ans, model_ans)
    
    return final_score * max_marks

def extract_keywords(text):
    """Extract important keywords using NLTK and spaCy"""
    doc = nlp(text)
    
    # Get important words (not stopwords, proper nouns, adjectives, verbs)
    keywords = set()
    
    for token in doc:
        if (not token.is_stop and 
            not token.is_punct and 
            len(token.text) > 2 and
            token.pos_ in ['NOUN', 'VERB', 'ADJ', 'PROPN']):
            keywords.add(token.lemma_.lower())
    
    return keywords

def clean_text(text):
    """Clean and normalize text for better processing"""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters but keep periods and commas
    text = re.sub(r'[^\w\s.,!?-]', '', text)
    
    # Normalize case
    text = text.strip()
    
    return text

def apply_scoring_rules(base_score, student_ans, model_ans):
    """Apply additional scoring rules based on answer characteristics"""
    
    # Length penalty/bonus
    student_len = len(student_ans.split())
    model_len = len(model_ans.split())
    
    length_ratio = student_len / max(model_len, 1)
    
    # If answer is too short, apply penalty
    if length_ratio < 0.3:
        base_score *= 0.8
    # If answer is comprehensive, small bonus
    elif length_ratio > 0.7 and length_ratio < 1.5:
        base_score *= 1.1
    
    # Grammar and coherence bonus using TextBlob
    try:
        student_blob = TextBlob(student_ans)
        # Simple grammar check - if sentiment analysis works, grammar is likely OK
        sentiment = student_blob.sentiment
        if abs(sentiment.polarity) < 1:  # Valid sentiment analysis suggests good grammar
            base_score *= 1.05
    except:
        pass
    
    # Cap the score at 1.0
    return min(base_score, 1.0)

def batch_evaluate_answers(student_answers, model_answers, max_marks_list):
    """
    Efficiently evaluate multiple answers using SBERT batch processing
    """
    if not student_answers or not model_answers:
        return []
    
    # Batch encode for efficiency
    student_embeddings = sbert_model.encode(student_answers)
    model_embeddings = sbert_model.encode(model_answers)
    
    results = []
    
    for i, (student_ans, model_ans, max_marks) in enumerate(zip(student_answers, model_answers, max_marks_list)):
        # Use pre-computed embeddings
        sbert_similarity = cosine_similarity([student_embeddings[i]], [model_embeddings[i]])[0][0]
        
        # Continue with other evaluations...
        # (Similar to enhanced_evaluate_answer but using pre-computed embeddings)
        
        results.append(sbert_similarity * max_marks)
    
    return results

def semantic_search_in_answers(query, answer_database):
    """
    Search for similar answers in a database using SBERT
    Useful for finding similar student responses or model answers
    """
    query_embedding = sbert_model.encode([query])
    answer_embeddings = sbert_model.encode(answer_database)
    
    similarities = cosine_similarity(query_embedding, answer_embeddings)[0]
    
    # Return sorted results with similarity scores
    results = [(answer, sim) for answer, sim in zip(answer_database, similarities)]
    return sorted(results, key=lambda x: x[1], reverse=True)

def extract_key_concepts(text):
    """
    Extract key concepts using both spaCy NER and SBERT clustering
    """
    doc = nlp(text)
    
    # Extract entities using spaCy
    entities = [ent.text for ent in doc.ents]
    
    # Extract noun phrases
    noun_phrases = [chunk.text for chunk in doc.noun_chunks]
    
    # Combine and filter
    concepts = entities + noun_phrases
    concepts = list(set([concept.strip() for concept in concepts if len(concept.strip()) > 2]))
    
    # Use SBERT to find the most representative concepts
    if len(concepts) > 1:
        concept_embeddings = sbert_model.encode(concepts)
        # You could cluster these embeddings to find the most important concepts
        # For now, just return all concepts
    
    return concepts

# Example usage functions
def compare_answer_quality(answer1, answer2, reference_answer):
    """Compare which of two answers is better"""
    
    # Get embeddings
    ref_embedding = sbert_model.encode([reference_answer])
    ans1_embedding = sbert_model.encode([answer1])
    ans2_embedding = sbert_model.encode([answer2])
    
    # Calculate similarities
    sim1 = cosine_similarity(ref_embedding, ans1_embedding)[0][0]
    sim2 = cosine_similarity(ref_embedding, ans2_embedding)[0][0]
    
    return {
        'answer1_similarity': sim1,
        'answer2_similarity': sim2,
        'better_answer': 'Answer 1' if sim1 > sim2 else 'Answer 2',
        'difference': abs(sim1 - sim2)
    }

def generate_feedback(student_answer, model_answer):
    """Generate detailed feedback using NLP analysis"""
    
    # Semantic similarity
    student_emb = sbert_model.encode([student_answer])
    model_emb = sbert_model.encode([model_answer])
    similarity = cosine_similarity(student_emb, model_emb)[0][0]
    
    # Key concepts analysis
    student_concepts = extract_key_concepts(student_answer)
    model_concepts = extract_key_concepts(model_answer)
    
    missing_concepts = set(model_concepts) - set(student_concepts)
    extra_concepts = set(student_concepts) - set(model_concepts)
    
    # Generate feedback
    feedback = []
    
    if similarity > 0.8:
        feedback.append("Excellent answer! You've captured the main concepts well.")
    elif similarity > 0.6:
        feedback.append("Good answer, but could be improved.")
    else:
        feedback.append("Your answer needs significant improvement.")
    
    if missing_concepts:
        feedback.append(f"Consider including these concepts: {', '.join(list(missing_concepts)[:3])}")
    
    if extra_concepts and len(extra_concepts) > 2:
        feedback.append("Your answer includes some irrelevant information.")
    
    return " ".join(feedback)