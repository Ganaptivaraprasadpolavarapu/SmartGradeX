"""
Setup script to install and test SBERT integration for SmartGradeX
Run this script to ensure everything is working correctly
"""

import subprocess
import sys

def install_requirements():
    """Install required packages if not already installed"""
    packages = [
        'sentence-transformers==3.3.1',
        'scikit-learn',
        'torch'  # Required by sentence-transformers
    ]
    
    for package in packages:
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
            print(f"✅ {package} installed successfully")
        except subprocess.CalledProcessError:
            print(f"❌ Failed to install {package}")

def test_imports():
    """Test if all required libraries can be imported"""
    print("\n=== Testing Imports ===")
    
    try:
        import sentence_transformers
        print("✅ sentence-transformers imported successfully")
    except ImportError as e:
        print(f"❌ sentence-transformers import failed: {e}")
        return False
    
    try:
        from sklearn.metrics.pairwise import cosine_similarity
        print("✅ sklearn.metrics imported successfully")
    except ImportError as e:
        print(f"❌ sklearn import failed: {e}")
        return False
    
    try:
        import torch
        print("✅ torch imported successfully")
    except ImportError as e:
        print(f"❌ torch import failed: {e}")
        return False
    
    return True

def test_sbert_model():
    """Test loading and using SBERT model"""
    print("\n=== Testing SBERT Model ===")
    
    try:
        from sentence_transformers import SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity
        
        print("Loading SBERT model (this may take a few minutes the first time)...")
        model = SentenceTransformer('all-MiniLM-L6-v2')
        print("✅ SBERT model loaded successfully")
        
        # Test encoding
        test_sentences = [
            "Python is a programming language",
            "Python is used for coding",
            "The weather is nice today"
        ]
        
        embeddings = model.encode(test_sentences)
        print(f"✅ Text encoding successful. Shape: {embeddings.shape}")
        
        # Test similarity
        similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
        print(f"✅ Similarity calculation successful. Similarity: {similarity:.3f}")
        
        return True
        
    except Exception as e:
        print(f"❌ SBERT model test failed: {e}")
        return False

def test_integration_with_existing_code():
    """Test integration with existing SmartGradeX code"""
    print("\n=== Testing Integration ===")
    
    try:
        # Test with sample data similar to your project
        from sentence_transformers import SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity
        
        model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Sample answers for testing
        model_answer = "Django is a high-level Python web framework that encourages rapid development and clean, pragmatic design. It follows the model-view-template (MVT) architectural pattern."
        
        student_answers = [
            "Django is a Python web framework that promotes rapid development and clean design using MVT pattern.",
            "Django is a web framework for Python. It helps build websites quickly.",
            "Django is good for websites."
        ]
        
        print("Testing answer evaluation...")
        
        model_embedding = model.encode([model_answer])
        
        for i, student_ans in enumerate(student_answers):
            student_embedding = model.encode([student_ans])
            similarity = cosine_similarity(model_embedding, student_embedding)[0][0]
            score = similarity * 10  # Assuming max marks = 10
            
            print(f"Answer {i+1}: Score = {score:.2f}/10 (Similarity: {similarity:.3f})")
        
        print("✅ Integration test successful")
        return True
        
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        return False

def main():
    """Run all setup and tests"""
    print("🚀 SmartGradeX SBERT Setup Script")
    print("="*50)
    
    # Step 1: Install requirements
    print("Step 1: Installing requirements...")
    install_requirements()
    
    # Step 2: Test imports
    if not test_imports():
        print("❌ Import tests failed. Please check your installation.")
        return
    
    # Step 3: Test SBERT model
    if not test_sbert_model():
        print("❌ SBERT model tests failed.")
        return
    
    # Step 4: Test integration
    if not test_integration_with_existing_code():
        print("❌ Integration tests failed.")
        return
    
    print("\n🎉 ALL TESTS PASSED!")
    print("\nNext steps:")
    print("1. Update your text_processing.py file using the SBERT_Implementation_Guide.py")
    print("2. Add SBERT imports and model loading")
    print("3. Replace your evaluate_answer function")
    print("4. Test with your existing exam data")
    
    print("\n📊 Benefits you'll get:")
    print("• More accurate answer evaluation")
    print("• Better semantic similarity detection")
    print("• Improved grading consistency")
    print("• Support for your PPT claims about using SBERT")

if __name__ == "__main__":
    main()