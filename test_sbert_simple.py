"""
Simple SBERT test without cv2 dependencies
"""

def test_sbert_only():
    """Test only SBERT functionality without other dependencies"""
    
    try:
        # Test SBERT import
        from sentence_transformers import SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity
        print("✅ SBERT imports successful")
        
        # Test model loading
        model = SentenceTransformer('all-MiniLM-L6-v2')
        print("✅ SBERT model loaded successfully")
        
        # Test encoding
        sentences = [
            "Django is a Python web framework",
            "Django is used for web development in Python", 
            "The weather is sunny today"
        ]
        
        embeddings = model.encode(sentences)
        print(f"✅ Text encoding successful. Shape: {embeddings.shape}")
        
        # Test similarity
        sim1 = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
        sim2 = cosine_similarity([embeddings[0]], [embeddings[2]])[0][0]
        
        print(f"✅ Similarity test successful:")
        print(f"   Django sentences similarity: {sim1:.3f}")
        print(f"   Django vs weather similarity: {sim2:.3f}")
        
        # Test for the actual grading function
        def simple_evaluate_answer(student_ans, model_ans, max_marks):
            """Simplified evaluation using only SBERT"""
            if not student_ans or not model_ans:
                return 0
            
            student_emb = model.encode([student_ans])
            model_emb = model.encode([model_ans])
            similarity = cosine_similarity(student_emb, model_emb)[0][0]
            
            return similarity * max_marks
        
        # Test evaluation
        model_answer = "Django is a high-level Python web framework that encourages rapid development and clean design."
        student_answer = "Django is a Python framework for web development that promotes quick development."
        
        score = simple_evaluate_answer(student_answer, model_answer, 10)
        print(f"✅ Answer evaluation test successful: {score:.2f}/10")
        
        return True
        
    except Exception as e:
        print(f"❌ SBERT test failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing SBERT Integration (Simplified)")
    print("=" * 50)
    success = test_sbert_only()
    if success:
        print("\n🎉 SBERT is working correctly!")
        print("You can now use SBERT in your SmartGradeX project.")
    else:
        print("\n❌ SBERT test failed. Check the error messages above.")