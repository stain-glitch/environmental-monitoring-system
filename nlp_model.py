import spacy
import re
from collections import Counter
import json

class NLPClassifier:
    def __init__(self):
        # Try to load spaCy model, fallback to basic processing
        try:
            self.nlp = spacy.load("en_core_web_sm")
            print("✅ spaCy model loaded successfully")
        except OSError:
            print("⚠️  spaCy model not found, using fallback processing")
            self.nlp = None
        
        # Enhanced keyword mappings for categories in English and Chichewa
        self.category_keywords = {
            'deforestation': {
                'en': ['tree cutting', 'deforestation', 'forest clearing', 'logging', 'timber', 'forest fire', 'burning trees', 'trees', 'forest', 'cutting trees', 'clearing forest'],
                'ny': ['kutema mitengo', 'kutema thonje', 'kulima m\'matondo', 'kutentha mitengo', 'mitengo', 'thonje', 'matondo']
            },
            'charcoal_burning': {
                'en': ['charcoal', 'charcoal burning', 'charcoal production', 'charcoal kiln', 'makala', 'charcoal making', 'burning charcoal'],
                'ny': ['kukha makala', 'kutentha makala', 'malangalanga', 'makala', 'kupanga makala']
            },
            'pollution': {
                'en': ['pollution', 'chemical spill', 'water pollution', 'air pollution', 'waste', 'contamination', 'smoke', 'dirty water', 'toxic', 'chemicals', 'garbage'],
                'ny': ['kudyetsa madzi', 'kudyetsa mpweya', 'zinyalala', 'utsi', 'makemikale', 'madzi owopsya', 'kupanga chinyezi']
            },
            'poaching': {
                'en': ['poaching', 'illegal hunting', 'wildlife', 'animal killing', 'bush meat', 'snare', 'trap', 'hunting', 'animals', 'wild animals'],
                'ny': ['kukolola', 'kuwawa nyama', 'kujalira nyama', 'kuomba nyama', 'nyama', 'kukadyetsa nyama', 'kugwira nyama']
            },
            'illegal_mining': {
                'en': ['illegal mining', 'mining', 'gold mining', 'sand mining', 'quarry', 'excavation', 'digging', 'mine', 'minerals'],
                'ny': ['kukumba mwankhanza', 'kukumba golide', 'kukumba mchenga', 'kukumba madoti', 'kukumba', 'golide', 'mchenga']
            },
            'illegal_dumping': {
                'en': ['illegal dumping', 'waste dumping', 'garbage dump', 'refuse', 'littering', 'dump site', 'dumping', 'trash', 'rubbish'],
                'ny': ['kutaya zinyalala', 'malo otayira zinyalala', 'kutaya zinyalala mwankhanza', 'zinyalala', 'kutaya']
            },
            'other': {
                'en': ['other', 'miscellaneous', 'unknown', 'not sure'],
                'ny': ['zina', 'zosadziwika', 'zinthu zina']
            }
        }
    
    def detect_language(self, text):
        """Improved language detection based on common Chichewa words"""
        text_lower = text.lower()
        
        # Common Chichewa words and patterns
        chichewa_indicators = [
            'ndi', 'kuti', 'ndiye', 'pamene', 'koma', 'mwina', 'zina', 'zonse',
            'kwa', 'pa', 'ku', 'na', 'ali', 'ati', 'ena', 'ife', 'inu', 'iwo',
            'mwa', 'mwe', 'mwi', 'ngati', 'chifukwa', 'pakati', 'pamwamba'
        ]
        
        # Count Chichewa indicators
        chichewa_count = sum(1 for word in chichewa_indicators if word in text_lower)
        total_words = len(text_lower.split())
        
        # If more than 20% are Chichewa indicators or specific Chichewa patterns found
        if chichewa_count > total_words * 0.2 or any(word in text_lower for word in ['makala', 'zinyalala', 'mitengo']):
            return 'ny'
        return 'en'
    
    def preprocess_text(self, text):
        """Clean and preprocess text"""
        text = text.lower().strip()
        text = re.sub(r'[^\w\s]', ' ', text)  # Replace punctuation with spaces
        text = re.sub(r'\s+', ' ', text)  # Remove extra spaces
        return text
    
    def classify_incident(self, title, description):
        """Classify incident based on title and description with improved accuracy"""
        combined_text = f"{title} {description}"
        print(f"🔍 Classifying text: {combined_text[:100]}...")
        
        language = self.detect_language(combined_text)
        processed_text = self.preprocess_text(combined_text)
        
        print(f"🌐 Detected language: {language}")
        print(f"📝 Processed text: {processed_text[:100]}...")
        
        # Tokenize using spaCy if available, otherwise use simple splitting
        if self.nlp:
            doc = self.nlp(processed_text)
            tokens = [token.lemma_.lower() for token in doc if not token.is_stop and token.is_alpha and len(token.text) > 2]
        else:
            # Fallback tokenization
            tokens = [word for word in processed_text.split() if len(word) > 2]
        
        print(f"🔤 Tokens extracted: {tokens}")
        
        # Calculate scores for each category
        scores = {}
        for category, keywords in self.category_keywords.items():
            if category == 'other':
                continue  # Skip 'other' category for scoring
                
            category_keywords = keywords[language]
            # Count exact matches and partial matches
            matches = 0
            for token in tokens:
                if any(keyword in token or token in keyword for keyword in category_keywords):
                    matches += 1
                # Also check for multi-word matches
                for keyword in category_keywords:
                    if ' ' in keyword and keyword in processed_text:
                        matches += 2  # Give more weight to multi-word matches
            
            scores[category] = matches
            print(f"📊 {category}: {matches} matches")
        
        # Get best match
        if sum(scores.values()) == 0:
            best_category = 'other'
            confidence = 0.1  # Low confidence for 'other'
            print("❓ No matches found, classifying as 'other'")
        else:
            best_category = max(scores, key=scores.get)
            max_score = scores[best_category]
            total_possible = len(tokens) * 2  # Approximate maximum possible score
            confidence = min(max_score / total_possible * 2, 1.0)  # Normalize confidence
            print(f"✅ Best match: {best_category} with confidence {confidence:.2f}")
        
        # Ensure minimum confidence for non-other categories
        if best_category != 'other' and confidence < 0.3:
            confidence = 0.3
        
        return best_category, round(confidence, 2)
    
    def extract_keywords(self, text, language='en'):
        """Extract relevant keywords from text"""
        processed_text = self.preprocess_text(text)
        
        if self.nlp:
            doc = self.nlp(processed_text)
            keywords = []
            for token in doc:
                if (not token.is_stop and 
                    not token.is_punct and 
                    token.is_alpha and 
                    len(token.text) > 2):
                    keywords.append(token.lemma_.lower())
        else:
            keywords = [word for word in processed_text.split() if len(word) > 2]
        
        return list(set(keywords))

# Test the classifier
if __name__ == "__main__":
    classifier = NLPClassifier()
    
    # Test cases
    test_cases = [
        ("Tree cutting in forest", "People are cutting trees illegally in the forest area"),
        ("Charcoal production", "I saw people making charcoal in the bush"),
        ("Water pollution", "The river is contaminated with chemicals from factory"),
        ("Illegal hunting", "Poachers are killing animals in the game reserve"),
        ("Gold mining", "Illegal mining activities found in the hills"),
        ("Garbage dumping", "People are dumping waste in unauthorized area"),
        ("Random issue", "Something strange is happening in the neighborhood")
    ]
    
    for title, description in test_cases:
        category, confidence = classifier.classify_incident(title, description)
        print(f"Title: {title}")
        print(f"Description: {description}")
        print(f"Category: {category}, Confidence: {confidence}")
        print("-" * 50)