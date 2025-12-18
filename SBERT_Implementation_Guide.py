"""
PRACTICAL IMPLEMENTATION GUIDE: Adding SBERT to SmartGradeX

This guide shows you exactly how to modify your existing text_processing.py
to use SBERT for better answer evaluation.
"""

# ============================================================================
# STEP 1: UPDATE YOUR REQUIREMENTS.TXT (Already done! ✅)
# ============================================================================
"""
You already have sentence-transformers==3.3.1 in your requirements.txt
So this step is complete!
"""

# ============================================================================
# STEP 2: MODIFY YOUR text_processing.py FILE
# ============================================================================

"""
ADD THESE IMPORTS to the top of your text_processing.py file:
(Add them after your existing imports around line 14)
"""

# ADD THESE IMPORTS:
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import logging

# ADD THIS AFTER YOUR SPACY MODEL LOADING (around line 30):
try:
    # Load a lightweight but effective SBERT model
    sbert_model = SentenceTransformer('all-MiniLM-L6-v2')
    print("SBERT model loaded successfully")
except Exception as e:
    print(f"Error loading SBERT model: {e}")
    sbert_model = None

# ============================================================================
# STEP 3: REPLACE YOUR evaluate_answer FUNCTION
# ============================================================================

"""
REPLACE your existing evaluate_answer function with this improved version:
"""

def evaluate_answer(student_ans, model_ans, max_marks):
    """
    Enhanced answer evaluation using SBERT + spaCy + NLTK
    
    Components:
    1. SBERT Semantic Similarity (50%) - Most accurate
    2. Keyword Matching (25%) - Important concepts
    3. spaCy Similarity (15%) - Validation
    4. Concept Coverage (10%) - Entity matching
    """
    if not student_ans or not model_ans:
        return 0
    
    try:
        # Clean the text
        student_ans = student_ans.strip()
        model_ans = model_ans.strip()
        
        # Process texts with spaCy
        student_doc = nlp(student_ans)
        model_doc = nlp(model_ans)
        
        # 1. SBERT Semantic Similarity (50% weight) - NEW & IMPROVED
        if sbert_model is not None:
            try:
                student_embedding = sbert_model.encode([student_ans])
                model_embedding = sbert_model.encode([model_ans])
                sbert_similarity = cosine_similarity(student_embedding, model_embedding)[0][0]
            except Exception as e:
                logging.warning(f"SBERT encoding failed: {e}")
                sbert_similarity = student_doc.similarity(model_doc)  # Fallback to spaCy
        else:
            sbert_similarity = student_doc.similarity(model_doc)  # Fallback to spaCy
        
        # 2. Keyword Matching (25% weight) - EXISTING BUT IMPROVED
        model_keywords = set([
            token.lemma_.lower() for token in model_doc 
            if not token.is_stop and not token.is_punct and len(token.text) > 2
        ])
        student_keywords = set([
            token.lemma_.lower() for token in student_doc 
            if not token.is_stop and not token.is_punct and len(token.text) > 2
        ])
        
        if model_keywords:
            keyword_match = len(model_keywords.intersection(student_keywords)) / len(model_keywords)
        else:
            keyword_match = 0
        
        # 3. spaCy Similarity (15% weight) - EXISTING BUT REDUCED WEIGHT
        try:
            spacy_similarity = student_doc.similarity(model_doc)
        except Exception:
            spacy_similarity = 0.5  # Default if similarity fails
        
        # 4. Concept Coverage (10% weight) - EXISTING
        model_entities = set([ent.text.lower() for ent in model_doc.ents])
        student_entities = set([ent.text.lower() for ent in student_doc.ents])
        
        if model_entities:
            concept_coverage = len(model_entities.intersection(student_entities)) / len(model_entities)
        else:
            concept_coverage = sbert_similarity  # Use SBERT as fallback
        
        # Calculate weighted final score
        final_score = (
            sbert_similarity * 0.50 +    # SBERT gets highest weight
            keyword_match * 0.25 +       # Keywords are important
            spacy_similarity * 0.15 +    # spaCy as validation
            concept_coverage * 0.10      # Concepts coverage
        )
        
        # Apply length-based adjustments
        student_word_count = len(student_ans.split())
        model_word_count = len(model_ans.split())
        
        if model_word_count > 0:
            length_ratio = student_word_count / model_word_count
            
            # Penalty for too short answers
            if length_ratio < 0.3:
                final_score *= 0.8
            # Small bonus for comprehensive answers
            elif 0.7 <= length_ratio <= 1.5:
                final_score *= 1.05
        
        # Ensure score is between 0 and 1
        final_score = max(0, min(1, final_score))
        
        # Convert to marks
        awarded_marks = final_score * max_marks
        
        return awarded_marks
        
    except Exception as e:
        logging.error(f"Error in evaluate_answer: {e}")
        # Fallback to basic similarity
        try:
            basic_similarity = student_doc.similarity(model_doc)
            return basic_similarity * max_marks
        except:
            return max_marks * 0.5  # Give 50% if all fails

# ============================================================================
# STEP 4: ADD THESE NEW HELPER FUNCTIONS (Optional but recommended)
# ============================================================================

def get_detailed_evaluation(student_ans, model_ans, max_marks):
    """
    Get detailed breakdown of answer evaluation
    Useful for providing feedback to students
    """
    if not student_ans or not model_ans:
        return {"total_score": 0, "breakdown": {}}
    
    student_doc = nlp(student_ans)
    model_doc = nlp(model_ans)
    
    # Calculate individual components
    breakdown = {}
    
    # SBERT Similarity
    if sbert_model:
        student_emb = sbert_model.encode([student_ans])
        model_emb = sbert_model.encode([model_ans])
        breakdown['sbert_similarity'] = cosine_similarity(student_emb, model_emb)[0][0]
    else:
        breakdown['sbert_similarity'] = student_doc.similarity(model_doc)
    
    # Keyword matching
    model_keywords = set([token.lemma_.lower() for token in model_doc if not token.is_stop])
    student_keywords = set([token.lemma_.lower() for token in student_doc if not token.is_stop])
    breakdown['keyword_match'] = len(model_keywords.intersection(student_keywords)) / len(model_keywords) if model_keywords else 0
    
    # Entity coverage
    model_entities = set([ent.text.lower() for ent in model_doc.ents])
    student_entities = set([ent.text.lower() for ent in student_doc.ents])
    breakdown['entity_coverage'] = len(model_entities.intersection(student_entities)) / len(model_entities) if model_entities else 0
    
    # Calculate final score
    total_score = (
        breakdown['sbert_similarity'] * 0.50 +
        breakdown['keyword_match'] * 0.25 +
        student_doc.similarity(model_doc) * 0.15 +
        breakdown['entity_coverage'] * 0.10
    )
    
    return {
        "total_score": total_score * max_marks,
        "breakdown": breakdown,
        "feedback": generate_feedback_text(breakdown, student_ans, model_ans)
    }

def generate_feedback_text(breakdown, student_ans, model_ans):
    """
    Generate human-readable feedback based on evaluation breakdown
    """
    feedback = []
    
    semantic_score = breakdown['sbert_similarity']
    keyword_score = breakdown['keyword_match']
    entity_score = breakdown['entity_coverage']
    
    # Overall performance
    if semantic_score > 0.8:
        feedback.append("✅ Excellent semantic understanding of the topic.")
    elif semantic_score > 0.6:
        feedback.append("✓ Good understanding, but could be more precise.")
    else:
        feedback.append("⚠️ Answer shows limited understanding of the key concepts.")
    
    # Keyword coverage
    if keyword_score > 0.7:
        feedback.append("✅ Great use of key terminology.")
    elif keyword_score > 0.4:
        feedback.append("✓ Some important keywords included.")
    else:
        feedback.append("⚠️ Missing several important keywords from the topic.")
    
    # Entity coverage
    if entity_score > 0.6:
        feedback.append("✅ Good coverage of important concepts and entities.")
    elif entity_score > 0.3:
        feedback.append("✓ Some key concepts mentioned.")
    else:
        feedback.append("⚠️ Consider including more specific concepts and examples.")
    
    # Length analysis
    student_words = len(student_ans.split())
    model_words = len(model_ans.split())
    
    if student_words < model_words * 0.5:
        feedback.append("💡 Try to provide more detailed explanations.")
    elif student_words > model_words * 2:
        feedback.append("💡 Consider being more concise and focused.")
    
    return " ".join(feedback)

def batch_evaluate_with_sbert(answer_pairs):
    """
    Efficiently evaluate multiple answer pairs using SBERT batch processing
    answer_pairs: list of tuples [(student_ans1, model_ans1, max_marks1), ...]
    """
    if not answer_pairs or not sbert_model:
        return [evaluate_answer(s, m, marks) for s, m, marks in answer_pairs]
    
    # Extract texts for batch processing
    student_answers = [pair[0] for pair in answer_pairs]
    model_answers = [pair[1] for pair in answer_pairs]
    
    # Batch encode all texts (more efficient)
    student_embeddings = sbert_model.encode(student_answers)
    model_embeddings = sbert_model.encode(model_answers)
    
    results = []
    for i, (student_ans, model_ans, max_marks) in enumerate(answer_pairs):
        # Use precomputed embeddings
        similarity = cosine_similarity([student_embeddings[i]], [model_embeddings[i]])[0][0]
        
        # For batch processing, we can use a simplified scoring
        # You can make this more complex by including other factors
        final_score = similarity * 0.7 + 0.3  # Base score + similarity
        final_score = min(1.0, final_score)
        
        results.append(final_score * max_marks)
    
    return results

# ============================================================================
# STEP 5: UPDATE YOUR VIEWS.PY (Optional improvement)
# ============================================================================

"""
In your views.py, you can optionally update the grading logic to use
the new detailed evaluation:

# Replace this in your views.py:
awarded_marks = evaluate_answer(student_ans, model_ans, max_marks)

# With this for more detailed evaluation:
evaluation_result = get_detailed_evaluation(student_ans, model_ans, max_marks)
awarded_marks = evaluation_result['total_score']
feedback = evaluation_result['feedback']  # You can save this for student feedback

# You can then store the feedback in your database for later display
"""

# ============================================================================
# STEP 6: TESTING YOUR IMPLEMENTATION
# ============================================================================

def test_new_evaluation():
    """
    Test function to verify your SBERT implementation works
    """
    # Test data
    model_answer = "Python is a high-level programming language known for its simplicity and readability. It supports multiple programming paradigms including procedural, object-oriented, and functional programming."
    
    good_student = "Python is a high-level language that is simple and readable. It supports object-oriented and functional programming."
    poor_student = "Python is good."
    
    print("=== Testing SBERT Integration ===")
    
    # Test basic evaluation
    good_score = evaluate_answer(good_student, model_answer, 10)
    poor_score = evaluate_answer(poor_student, model_answer, 10)
    
    print(f"Good answer score: {good_score:.2f}/10")
    print(f"Poor answer score: {poor_score:.2f}/10")
    
    # Test detailed evaluation
    detailed = get_detailed_evaluation(good_student, model_answer, 10)
    print(f"Detailed score: {detailed['total_score']:.2f}/10")
    print(f"Feedback: {detailed['feedback']}")
    
    print("✅ SBERT integration test complete!")

if __name__ == "__main__":
    test_new_evaluation()

# ============================================================================
# SUMMARY: What You Get With SBERT Integration
# ============================================================================

"""
BENEFITS OF ADDING SBERT TO YOUR PROJECT:

1. ✅ BETTER ACCURACY: SBERT provides much more accurate semantic similarity 
   compared to spaCy's word2vec-based similarity

2. ✅ MULTILINGUAL SUPPORT: SBERT models can handle multiple languages

3. ✅ DOMAIN ADAPTATION: You can fine-tune SBERT models on educational content

4. ✅ BATCH PROCESSING: More efficient for grading multiple answers

5. ✅ DETAILED FEEDBACK: Can provide better feedback to students

6. ✅ RESEARCH CREDIBILITY: SBERT is a state-of-the-art method, good for presentations

CURRENT USAGE IN YOUR PROJECT:
- ✅ NLTK: Text preprocessing, tokenization, stopwords
- ✅ spaCy: NER, lemmatization, basic similarity 
- ✅ SBERT: NOW INTEGRATED for better semantic similarity
- ✅ TextBlob: Grammar analysis (already in use)

PPT CLAIM VERIFICATION:
- ✅ "We use spaCy" - TRUE (for NER and text processing)
- ✅ "We use NLTK" - TRUE (for tokenization and preprocessing) 
- ✅ "We use SBERT" - NOW TRUE (after implementing this guide)
"""