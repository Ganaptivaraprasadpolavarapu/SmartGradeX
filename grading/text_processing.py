"""
This module contains enhanced text processing functions for SmartGradeX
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
import logging

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('punkt')
    nltk.download('stopwords')

# Load spaCy model
try:
    nlp = spacy.load('en_core_web_sm')
except:
    import subprocess
    subprocess.run(['python', '-m', 'spacy', 'download', 'en_core_web_sm'])
    nlp = spacy.load('en_core_web_sm')

# Load SBERT model
try:
    sbert_model = SentenceTransformer('all-MiniLM-L6-v2')
    print("✅ SBERT model loaded successfully")
except Exception as e:
    print(f"⚠️ Error loading SBERT model: {e}")
    sbert_model = None

def preprocess_image(image):
    """Advanced image preprocessing for better OCR results."""
    # Convert PIL Image to cv2 format
    img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    
    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Denoise
    denoised = cv2.fastNlMeansDenoising(gray)
    
    # Adaptive thresholding
    thresh = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 11, 2
    )
    
    # Deskew if needed
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) > 0:  # Check if any non-zero points exist
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = 90 + angle
        center = (img.shape[1] // 2, img.shape[0] // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            thresh, M, (img.shape[1], img.shape[0]),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE
        )
    else:
        rotated = thresh
    
    # Convert back to PIL Image
    return Image.fromarray(rotated)

def clean_extracted_text(text):
    """Post-process extracted text for better quality."""
    # Remove extra whitespace and normalize line endings
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\n\s*\n', '\n\n', text)
    
    # Fix common OCR errors
    ocr_fixes = {
        '|': 'I',
        '0': 'O',
        '1': 'l',
        'ﬁ': 'fi',
        'ﬂ': 'fl',
        "'": "'",
        '"': '"',
        '"': '"',
        '—': '-',
        '…': '...'
    }
    
    for wrong, correct in ocr_fixes.items():
        text = text.replace(wrong, correct)
    
    # Fix sentence boundaries
    sentences = sent_tokenize(text)
    text = ' '.join(sentences)
    
    # Normalize punctuation
    text = re.sub(r'[\"\']', '"', text)
    text = re.sub(r'\s+([.,!?])', r'\1', text)
    
    # Remove repeated punctuation
    text = re.sub(r'([.,!?]){2,}', r'\1', text)
    
    return text.strip()

def extract_text_from_pdf(pdf_path, exam_type='DESCRIPTIVE'):
    """
    Enhanced text extractor with advanced preprocessing and post-processing.
    """
    try:
        images = convert_from_path(pdf_path)
        full_text = ""
        
        # Configure Tesseract based on exam type
        if exam_type == 'DESCRIPTIVE':
            config = r'--oem 3 --psm 3 -c textord_heavy_nr=1 -c tessedit_pageseg_mode=1'
        else:  # MCQ
            config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=ABCDabcd123456789.'
        
        for pil_image in images:
            # Apply preprocessing
            processed_img = preprocess_image(pil_image)
            
            # Extract text with optimized settings
            page_text = pytesseract.image_to_string(
                processed_img,
                config=config,
                lang='eng'
            )
            
            # Post-process the extracted text
            page_text = clean_extracted_text(page_text)
            
            full_text += page_text + "\n"
            
        return full_text
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"Error: Could not process PDF. Details: {str(e)}"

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
                print(f"SBERT Similarity: {sbert_similarity:.3f}")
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

def get_detailed_evaluation(student_ans, model_ans, max_marks):
    """
    Get detailed breakdown of answer evaluation with SBERT
    Useful for providing feedback to students and instructors
    """
    if not student_ans or not model_ans:
        return {"total_score": 0, "breakdown": {}, "feedback": "No answer provided"}
    
    try:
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
        model_keywords = set([token.lemma_.lower() for token in model_doc if not token.is_stop and len(token.text) > 2])
        student_keywords = set([token.lemma_.lower() for token in student_doc if not token.is_stop and len(token.text) > 2])
        breakdown['keyword_match'] = len(model_keywords.intersection(student_keywords)) / len(model_keywords) if model_keywords else 0
        
        # Entity coverage
        model_entities = set([ent.text.lower() for ent in model_doc.ents])
        student_entities = set([ent.text.lower() for ent in student_doc.ents])
        breakdown['entity_coverage'] = len(model_entities.intersection(student_entities)) / len(model_entities) if model_entities else 0
        
        # spaCy similarity
        breakdown['spacy_similarity'] = student_doc.similarity(model_doc)
        
        # Calculate final score
        total_score = (
            breakdown['sbert_similarity'] * 0.50 +
            breakdown['keyword_match'] * 0.25 +
            breakdown['spacy_similarity'] * 0.15 +
            breakdown['entity_coverage'] * 0.10
        )
        
        return {
            "total_score": total_score * max_marks,
            "percentage": total_score * 100,
            "breakdown": breakdown,
            "feedback": generate_feedback_text(breakdown, student_ans, model_ans)
        }
        
    except Exception as e:
        logging.error(f"Error in get_detailed_evaluation: {e}")
        return {"total_score": max_marks * 0.5, "breakdown": {}, "feedback": "Error in evaluation"}

def generate_feedback_text(breakdown, student_ans, model_ans):
    """
    Generate human-readable feedback based on evaluation breakdown
    """
    feedback = []
    
    semantic_score = breakdown.get('sbert_similarity', 0)
    keyword_score = breakdown.get('keyword_match', 0)
    entity_score = breakdown.get('entity_coverage', 0)
    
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
        feedback.append("💡 Consider including more specific concepts and examples.")
    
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
    Returns: list of awarded marks
    """
    if not answer_pairs or not sbert_model:
        return [evaluate_answer(s, m, marks) for s, m, marks in answer_pairs]
    
    try:
        # Extract texts for batch processing
        student_answers = [pair[0] for pair in answer_pairs]
        model_answers = [pair[1] for pair in answer_pairs]
        
        # Batch encode all texts (more efficient than one-by-one)
        student_embeddings = sbert_model.encode(student_answers)
        model_embeddings = sbert_model.encode(model_answers)
        
        results = []
        
        for i, (student_ans, model_ans, max_marks) in enumerate(answer_pairs):
            # Use precomputed embeddings
            similarity = cosine_similarity([student_embeddings[i]], [model_embeddings[i]])[0][0]
            
            # Apply basic scoring (can be enhanced with other factors)
            final_score = similarity * 0.8 + 0.2  # Base score + similarity
            final_score = min(1.0, final_score)
            
            results.append(final_score * max_marks)
        
        return results
        
    except Exception as e:
        logging.error(f"Error in batch_evaluate_with_sbert: {e}")
        # Fallback to individual evaluation
        return [evaluate_answer(s, m, marks) for s, m, marks in answer_pairs]

def compare_answer_quality(answer1, answer2, reference_answer):
    """
    Compare which of two answers is better using SBERT
    Returns comparison results with detailed analysis
    """
    if not sbert_model:
        return {"error": "SBERT model not available"}
    
    try:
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
            'difference': abs(sim1 - sim2),
            'confidence': 'High' if abs(sim1 - sim2) > 0.1 else 'Medium' if abs(sim1 - sim2) > 0.05 else 'Low'
        }
        
    except Exception as e:
        logging.error(f"Error in compare_answer_quality: {e}")
        return {"error": f"Comparison failed: {str(e)}"}

def test_sbert_integration():
    """
    Test function to verify SBERT integration is working correctly
    """
    print("🧪 Testing SBERT Integration in SmartGradeX")
    print("=" * 50)
    
    # Test data
    model_answer = "Django is a high-level Python web framework that encourages rapid development and clean, pragmatic design. It follows the Model-View-Template (MVT) architectural pattern and includes an ORM for database operations."
    
    test_answers = [
        ("Django is a Python web framework that promotes rapid development and clean design using MVT pattern and includes ORM.", "Excellent Answer"),
        ("Django is a web framework for Python. It helps build websites quickly and has database features.", "Good Answer"),
        ("Django is a framework.", "Poor Answer"),
        ("", "Empty Answer")
    ]
    
    print("Model Answer:", model_answer[:80] + "...")
    print("\nEvaluating test answers:")
    print("-" * 30)
    
    for i, (student_ans, description) in enumerate(test_answers, 1):
        if student_ans:
            # Basic evaluation
            score = evaluate_answer(student_ans, model_answer, 10)
            
            # Detailed evaluation
            detailed = get_detailed_evaluation(student_ans, model_answer, 10)
            
            print(f"\n{i}. {description}")
            print(f"   Answer: {student_ans[:50]}{'...' if len(student_ans) > 50 else ''}")
            print(f"   Score: {score:.2f}/10 ({detailed['percentage']:.1f}%)")
            
            if sbert_model:
                print(f"   SBERT Similarity: {detailed['breakdown'].get('sbert_similarity', 0):.3f}")
            print(f"   Feedback: {detailed['feedback'][:100]}...")
        else:
            score = evaluate_answer(student_ans, model_answer, 10)
            print(f"\n{i}. {description}: {score:.2f}/10")
    
    # Test batch processing
    if len(test_answers) > 1:
        print(f"\n📊 Testing Batch Processing...")
        answer_pairs = [(ans[0], model_answer, 10) for ans in test_answers if ans[0]]
        batch_scores = batch_evaluate_with_sbert(answer_pairs)
        print(f"Batch processed {len(batch_scores)} answers successfully")
    
    print(f"\n✅ SBERT Integration Test Complete!")
    print(f"SBERT Model Status: {'Loaded' if sbert_model else 'Not Available'}")

if __name__ == "__main__":
    test_sbert_integration()