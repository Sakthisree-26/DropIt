import re

filepath = "/Users/pyt/Desktop/E waste Platform/server/main.py"
with open(filepath, "r") as f:
    orig_content = f.read()

# 1. Fix the valuation_service imports
new_content = re.sub(
    r"from valuation_service import \([\s\S]*?\)",
    r"from valuation_service import valuate_device\nfrom question_schema import SCHEMAS",
    orig_content
)
new_content = re.sub(
    r"from valuation_service import .*?\n",
    r"from valuation_service import valuate_device\nfrom question_schema import SCHEMAS\n",
    new_content
)

# 2. Replace /estimate-questions
estimate_questions_pattern = r'@app\.post\("/estimate-questions"\)\nasync def estimate_questions.*?return \{[\s\S]*?\}'
replacement_eq = '''@app.post("/estimate-questions")
async def estimate_questions(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="INVALID FILE TYPE. WE ONLY ACCEPT IMAGES.")
    
    image_bytes = await file.read()
    prediction_data = classifier.predict(image_bytes)
    category = prediction_data.get("label", "Mobile")
    top_predictions = prediction_data.get("top_predictions", [])
    
    # We now fetch STATIC schemas rather than calling LLM
    questions = SCHEMAS.get(category, SCHEMAS["Default"])
    
    return {
        "CLASSIFICATION": category,
        "TOP_PREDICTIONS": top_predictions,
        "CONFIDENCE": prediction_data.get("confidence", 0),
        "QUESTIONS": questions,
        "MESSAGE": "PLEASE ANSWER A FEW QUESTIONS FOR A TRUSTED VALUATION"
    }'''
new_content = re.sub(estimate_questions_pattern, replacement_eq, new_content, flags=re.DOTALL)

# 3. Replace /estimate-price 
estimate_price_pattern = r'@app\.post\("/estimate-price"\)\nasync def estimate_price\([\s\S]*?(?=\n\n(?:@app|def |#))'
replacement_ep = '''@app.post("/estimate-price")
async def estimate_price(
    file: UploadFile = File(...),
    clarifications: Optional[str] = Form(None)
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="INVALID FILE TYPE. WE ONLY ACCEPT IMAGES.")
    try:
        image_bytes = await file.read()
        
        user_inputs = {}
        if clarifications:
            try:
                user_inputs = json.loads(clarifications)
            except Exception:
                pass
                
        # Call into new fully dynamic pipeline
        result = await valuate_device(image_bytes, user_inputs)
        return result
        
    except Exception as e:
        print(f"Error during estimation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))'''

new_content = re.sub(estimate_price_pattern, replacement_ep, new_content, flags=re.DOTALL)

with open(filepath, "w") as f:
    f.write(new_content)

print("Patched main.py successfully.")
