# finetune_lora.py - teach a small open model to label alerts by training a small add-on (LoRA), not the whole model
import json
import sys

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = sys.argv[1] if len(sys.argv) > 1 else "Qwen/Qwen2.5-0.5B-Instruct"   # small, open licence, no sign-up
SYSTEM = "Label the security alert. Reply only with JSON: severity (info, low, medium or high) and reason."
device = "cuda" if torch.cuda.is_available() else "cpu"

tok = AutoTokenizer.from_pretrained(BASE)
model = AutoModelForCausalLM.from_pretrained(BASE, use_safetensors=True).to(device)   # safetensors only: never a pickle file
model = get_peft_model(model, LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05,
                                         target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM"))
model.print_trainable_parameters()


def encode(example):
    prompt = tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": example["alert"]}],
                                     tokenize=False, add_generation_prompt=True)
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    a = tok(json.dumps(example["label"]) + tok.eos_token, add_special_tokens=False)["input_ids"]
    return torch.tensor([p + a]), torch.tensor([[-100] * len(p) + a])        # -100: don't learn the question, only the answer


with open("alerts.jsonl", encoding="utf-8") as f:
    examples = [json.loads(line) for line in f if line.strip()]
batches = [encode(e) for e in examples]
optimiser = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=2e-4)

model.train()
for epoch in range(1, 4):
    total = 0.0
    for ids, labels in batches:
        loss = model(input_ids=ids.to(device), labels=labels.to(device)).loss
        loss.backward()
        optimiser.step()
        optimiser.zero_grad()
        total += loss.item()
    print(f"epoch {epoch}: loss {total / len(batches):.3f}")

model.save_pretrained("labmate-lora")       # only the small add-on, as safetensors
print("Saved the adapter to labmate-lora")
