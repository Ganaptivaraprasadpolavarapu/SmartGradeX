"""
SBERT-only text processing module for SmartGradeX
This version focuses only on SBERT integration without cv2 dependencies
"""
import logging
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Load SBERT model
try:
    sbert_model = SentenceTransformer('all-MiniLM-L6-v2')
    print("✅ SBERT model loaded successfully")
except Exception as e:
    print(f"⚠️ Error loading SBERT model: {e}")
    sbert_model = None

def evaluate_answer_with_sbert(student_ans, model_ans, max_marks):
    """
    Enhanced answer evaluation using SBERT for semantic similarity
    """
    if not student_ans or not model_ans:
        return 0
    
    try:
        # Clean the text
        student_ans = student_ans.strip()
        model_ans = model_ans.strip()
        
        if not student_ans or not model_ans:
            return 0
        
        # 1. SBERT Semantic Similarity (Primary method - 70%)
        if sbert_model is not None:
            try:
                student_embedding = sbert_model.encode([student_ans])
                model_embedding = sbert_model.encode([model_ans])
                sbert_similarity = cosine_similarity(student_embedding, model_embedding)[0][0]
                print(f"SBERT Similarity: {sbert_similarity:.3f}")
            except Exception as e:
                logging.warning(f"SBERT encoding failed: {e}")
                sbert_similarity = 0.5  # Default fallback
        else:
            sbert_similarity = 0.5  # Default if SBERT not available
        
        # 2. Length-based scoring (20%)
        student_word_count = len(student_ans.split())
        model_word_count = len(model_ans.split())
        
        if model_word_count > 0:
            length_ratio = student_word_count / model_word_count
            # Normalize length score
            if length_ratio < 0.3:
                length_score = 0.5  # Too short
            elif length_ratio > 2.0:
                length_score = 0.7  # Too long
            else:
                length_score = min(1.0, 0.5 + (length_ratio * 0.5))
        else:
            length_score = 0.5
        
        # 3. Basic keyword matching (10%)
        model_words = set(model_ans.lower().split())
        student_words = set(student_ans.lower().split())
        
        if model_words:
            keyword_overlap = len(model_words.intersection(student_words)) / len(model_words)
        else:
            keyword_overlap = 0
        
        # Calculate weighted final score
        final_score = (
            sbert_similarity * 0.70 +    # SBERT gets highest weight
            length_score * 0.20 +        # Length consideration
            keyword_overlap * 0.10       # Basic keyword matching
        )
        
        # Ensure score is between 0 and 1
        final_score = max(0, min(1, final_score))
        
        # Convert to marks
        awarded_marks = final_score * max_marks
        
        print(f"Final Score Breakdown:")
        print(f"  - SBERT Similarity: {sbert_similarity:.3f} (70% weight)")
        print(f"  - Length Score: {length_score:.3f} (20% weight)")
        print(f"  - Keyword Overlap: {keyword_overlap:.3f} (10% weight)")
        print(f"  - Final Score: {final_score:.3f}")
        print(f"  - Awarded Marks: {awarded_marks:.2f}/{max_marks}")
        
        return awarded_marks
        
    except Exception as e:
        logging.error(f"Error in evaluate_answer_with_sbert: {e}")
        return max_marks * 0.5  # Give 50% if evaluation fails

def batch_evaluate_answers_sbert(answer_pairs):
    """
    Efficiently evaluate multiple answer pairs using SBERT batch processing
    answer_pairs: list of tuples [(student_ans1, model_ans1, max_marks1), ...]
    """
    if not answer_pairs or not sbert_model:
        return [evaluate_answer_with_sbert(s, m, marks) for s, m, marks in answer_pairs]
    
    try:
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
            
            # Apply simplified scoring for batch processing
            final_score = similarity * 0.8 + 0.2  # Base score + similarity
            final_score = min(1.0, final_score)
            
            results.append(final_score * max_marks)
        
        return results
        
    except Exception as e:
        logging.error(f"Error in batch_evaluate_answers_sbert: {e}")
        # Fallback to individual evaluation
        return [evaluate_answer_with_sbert(s, m, marks) for s, m, marks in answer_pairs]

def test_sbert_grading():
    """Test SBERT grading functionality"""
    print("🧪 Testing SBERT Grading System")
    print("=" * 50)
    
    # Test data
    model_answer = "Django is a high-level Python web framework that encourages rapid development and clean, pragmatic design. It follows the Model-View-Template (MVT) architectural pattern."
    
    test_cases = [
        ("Django is a Python web framework that promotes rapid development and clean design using MVT pattern.", "Excellent Answer"),
        ("Django is a web framework for Python. It helps build websites quickly.", "Good Answer"),
        ("Django is a framework.", "Poor Answer"),
        ("This is completely unrelated to Django or web frameworks.", "Unrelated Answer"),
        ("", "Empty Answer")
    ]
    
    print(f"Model Answer: {model_answer}")
    print("\nEvaluating test answers:")
    print("-" * 60)
    
    for i, (student_ans, description) in enumerate(test_cases, 1):
        print(f"\n{i}. {description}")
        print(f"   Student Answer: '{student_ans}'")
        
        score = evaluate_answer_with_sbert(student_ans, model_answer, 10)
        print(f"   Final Grade: {score:.2f}/10")
        print("-" * 30)
    
    # Test batch processing
    if len(test_cases) > 1:
        print(f"\n📊 Testing Batch Processing...")
        answer_pairs = [(ans[0], model_answer, 10) for ans in test_cases if ans[0]]
        batch_scores = batch_evaluate_answers_sbert(answer_pairs)
        print(f"Batch processed {len(batch_scores)} answers:")
        for i, score in enumerate(batch_scores):
            print(f"  Answer {i+1}: {score:.2f}/10")
    
    print(f"\n✅ SBERT Grading Test Complete!")

if __name__ == "__main__":
    test_sbert_grading()