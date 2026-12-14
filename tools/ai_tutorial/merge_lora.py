# merge_lora.py - fold the add-on into the model, so Ollama can load it as one model
import sys

from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = sys.argv[1] if len(sys.argv) > 1 else "Qwen/Qwen2.5-0.5B-Instruct"
base = AutoModelForCausalLM.from_pretrained(BASE, use_safetensors=True)
merged = PeftModel.from_pretrained(base, "labmate-lora").merge_and_unload()
merged.save_pretrained("labmate-merged", safe_serialization=True)
AutoTokenizer.from_pretrained(BASE).save_pretrained("labmate-merged")
print("Saved the merged model to labmate-merged")
