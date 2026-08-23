from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained("facebook/nllb-200-distilled-600M")

print("Loading model...")
model = AutoModelForSeq2SeqLM.from_pretrained("facebook/nllb-200-distilled-600M")

print("✅ Model loaded successfully!")