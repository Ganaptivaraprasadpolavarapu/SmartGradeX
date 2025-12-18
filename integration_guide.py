"""
Integration guide: How to update your existing text_processing.py to use SBERT
"""

# STEP 1: Add SBERT to your existing imports in text_processing.py
"""
Add these imports to your existing text_processing.py:

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Add this after loading spaCy model
sbert_model = SentenceTransformer('all-MiniLM-L6-v2')
"""

# STEP 2: Update your evaluate_answer function
def updated_evaluate_answer(student_ans, model_ans, max_marks):
    """
    This is how you can update your existing evaluate_answer function
    """
    if not student_ans or not model_ans:
        return 0
    
    # Process texts with spaCy (keep existing)
    student_doc = nlp(student_ans)
    model_doc = nlp(model_ans)
    
    # 1. SBERT Semantic Similarity (NEW - More accurate than spaCy similarity)
    student_embedding = sbert_model.encode([student_ans])
    model_embedding = sbert_model.encode([model_ans])
    sbert_similarity = cosine_similarity(student_embedding, model_embedding)[0][0]
    
    # 2. Keep your existing spaCy similarity as backup (EXISTING)
    spacy_similarity = student_doc.similarity(model_doc)
    
    # 3. Keyword Matching (EXISTING - Keep as is)
    model_keywords = set([token.lemma_ for token in model_doc if not token.is_stop])
    student_keywords = set([token.lemma_ for token in student_doc if not token.is_stop])
    
    if model_keywords:
        keyword_match = len(model_keywords.intersection(student_keywords)) / len(model_keywords)
    else:
        keyword_match = 0
    
    # 4. Concept Coverage (EXISTING - Keep as is)
    model_entities = set([ent.text.lower() for ent in model_doc.ents])
    student_entities = set([ent.text.lower() for ent in student_doc.ents])
    
    if model_entities:
        concept_coverage = len(model_entities.intersection(student_entities)) / len(model_entities)
    else:
        concept_coverage = sbert_similarity  # Use SBERT instead of spaCy fallback
    
    # 5. Grammar and Structure (EXISTING - Keep as is)
    student_blob = TextBlob(student_ans)
    model_blob = TextBlob(model_ans)
    sent_ratio = min(1.0, len(student_blob.sentences) / max(1, len(model_blob.sentences)))
    grammar_score = sent_ratio
    
    # UPDATED: New weighted score with SBERT having more importance
    final_score = (
        sbert_similarity * 0.5 +      # NEW: SBERT gets highest weight
        spacy_similarity * 0.1 +      # REDUCED: spaCy as validation
        keyword_match * 0.25 +        # EXISTING: Keywords important
        concept_coverage * 0.1 +      # EXISTING: Concepts
        grammar_score * 0.05          # EXISTING: Grammar
    )
    
    # Convert to marks
    awarded_marks = final_score * max_marks
    return awarded_marks

# STEP 3: Additional helper functions you can add

def get_answer_insights(student_ans, model_ans):
    """
    NEW: Get detailed insights about the answer quality
    """
    # SBERT similarity
    student_emb = sbert_model.encode([student_ans])
    model_emb = sbert_model.encode([model_ans])
    similarity = cosine_similarity(student_emb, model_emb)[0][0]
    
    # spaCy analysis
    student_doc = nlp(student_ans)
    model_doc = nlp(model_ans)
    
    # Extract key information
    insights = {
        'semantic_similarity': similarity,
        'answer_length_ratio': len(student_ans.split()) / len(model_ans.split()),
        'key_entities_found': len(set([ent.text.lower() for ent in student_doc.ents])),
        'model_entities_total': len(set([ent.text.lower() for ent in model_doc.ents])),
        'similarity_level': 'High' if similarity > 0.8 else 'Medium' if similarity > 0.6 else 'Low'
    }
    
    return insights

def batch_process_submissions(submissions_data):
    """
    NEW: Efficiently process multiple submissions at once
    This is more efficient than processing one by one
    """
    student_answers = [sub['student_answer'] for sub in submissions_data]
    model_answers = [sub['model_answer'] for sub in submissions_data]
    
    # Batch encoding is more efficient
    student_embeddings = sbert_model.encode(student_answers)
    model_embeddings = sbert_model.encode(model_answers)
    
    results = []
    for i, sub in enumerate(submissions_data):
        similarity = cosine_similarity([student_embeddings[i]], [model_embeddings[i]])[0][0]
        
        # You can add more analysis here
        result = {
            'submission_id': sub['id'],
            'similarity_score': similarity,
            'predicted_marks': similarity * sub['max_marks']
        }
        results.append(result)
    
    return results