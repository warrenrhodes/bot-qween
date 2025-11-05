# Rasa + LLM Integration Guide

## 🎯 Architecture Overview

This bot uses a **hybrid approach** combining the best of both worlds:

- **Rasa NLU**: Handles intent classification and entity extraction (trained on `data/nlu.yml`)
- **LLM (via OpenRouter)**: Generates natural, contextual responses

### Why This Approach?

✅ **Rasa's Strengths**: Reliable intent classification, entity extraction, conversation flow management  
✅ **LLM's Strengths**: Natural language generation, contextual understanding, flexible responses  
✅ **No Manual Rules**: No need to manually define intent patterns in code  
✅ **Scalable**: Easy to add new intents by just updating `nlu.yml` and retraining

---

## 📁 Project Structure

```
bot-qwen/
├── actions/
│   ├── actions.py              # Rasa custom actions (NEW - integrates with IntentHandler)
│   ├── intent_handler.py       # Business logic for each intent
│   ├── nlp_processor.py        # NLU processing (UPDATED - now uses Rasa primarily)
│   ├── response_generator.py   # LLM-based response generation
│   ├── cart_service.py         # Cart management
│   └── order_service.py        # Order processing
├── data/
│   ├── nlu.yml                 # Training data for Rasa NLU
│   └── stories.yml             # Conversation flows
├── domain.yml                  # Rasa domain configuration
├── config.yml                  # Rasa pipeline configuration
└── endpoints.yml               # Rasa endpoints (action server)
```

---

## 🔄 How It Works

### Flow Diagram

```
User Message
    ↓
[Rasa NLU] → Detects Intent + Entities (trained model)
    ↓
[Rasa Core] → Decides which action to trigger
    ↓
[Custom Action] → Calls IntentHandler with intent/entities
    ↓
[IntentHandler] → Executes business logic (cart, search, etc.)
    ↓
[ResponseGenerator] → Uses LLM to generate natural response
    ↓
Response to User
```

### Example

**User**: "Show me vegetarian pizzas under 5000 XAF"

1. **Rasa NLU** detects:
   - Intent: `search_menu`
   - Entities: `dietary_preference: vegetarian`, `food_name: pizza`, `price_range: 5000`

2. **Rasa Core** triggers: `action_search_menu`

3. **Custom Action** (`actions.py`):
   - Extracts intent and entities from Rasa
   - Calls `IntentHandler.handle_search_menu()`

4. **IntentHandler** (`intent_handler.py`):
   - Queries database with filters
   - Prepares data (menu items, prices, etc.)

5. **ResponseGenerator** (`response_generator.py`):
   - Takes intent, data, and user message
   - Uses LLM to generate natural response like:
   > "🍕 Great choice! I found 3 delicious vegetarian pizzas under 5000 XAF:
   > 
   > • **Margherita Pizza** - 4500 XAF
   >   _Fresh mozzarella, tomato sauce, basil_
   > 
   > • **Veggie Supreme** - 4800 XAF
   >   _Peppers, mushrooms, olives, onions_
   > 
   > Would you like to add any to your cart?"

---

## 🚀 Setup Instructions

### 1. Install Dependencies

```bash
# Install Rasa
pip install rasa

# Install action server dependencies
pip install rasa-sdk

# Your existing dependencies
pip install -r requirements.txt
```

### 2. Train Rasa Model

```bash
# Train the model with your NLU data
rasa train

# This creates a model in models/ directory
```

### 3. Start Rasa Action Server

```bash
# In one terminal, start the action server
rasa run actions --port 5055
```

This runs your custom actions from `actions/actions.py`.

### 4. Start Rasa Server

```bash
# In another terminal, start Rasa server
rasa run --enable-api --cors "*" --port 5005
```

### 5. Run Your Bot

```bash
# In a third terminal, run your Telegram bot
python main.py --platform telegram
```

---

## 📝 Adding New Intents

### Step 1: Add Training Data

Edit `data/nlu.yml`:

```yaml
- intent: ask_delivery_time
  examples: |
    - how long will delivery take
    - when will my food arrive
    - delivery time
    - how fast can you deliver
    - combien de temps pour la livraison
```

### Step 2: Update Domain

Edit `domain.yml`:

```yaml
intents:
  - ask_delivery_time  # Add your new intent

actions:
  - action_handle_intent  # This generic action handles all intents
```

### Step 3: Add Handler Logic

Edit `actions/intent_handler.py`:

```python
def handle(self, intent: str, entities: Dict, session: UserSession, message: str) -> str:
    handlers = {
        "greeting": self.handle_greeting,
        "search_menu": self.handle_search_menu,
        "ask_delivery_time": self.handle_delivery_time,  # Add new handler
        # ... other handlers
    }
    
    handler = handlers.get(intent, self.handle_general_question)
    return handler(entities, session, message)

def handle_delivery_time(self, entities: Dict, session: UserSession, message: str) -> str:
    """Handle delivery time questions"""
    data = {
        "estimated_time": "30-45 minutes",
        "restaurant_distance": "5 km"
    }
    
    return self.response_gen.generate_response(
        "ask_delivery_time", data, message, session.state
    )
```

### Step 4: Retrain

```bash
rasa train
```

That's it! No need to write manual rules or patterns.

---

## 🔧 Configuration

### Rasa NLU Pipeline (`config.yml`)

```yaml
pipeline:
  - name: WhitespaceTokenizer
  - name: RegexFeaturizer
  - name: LexicalSyntacticFeaturizer
  - name: CountVectorsFeaturizer
  - name: DIETClassifier  # Main intent classifier
    epochs: 100
    entity_recognition: true
    intent_classification: true
```

### LLM Configuration

Edit `config/config.py`:

```python
OPENROUTER_API_KEY = "your-api-key"
USE_RASA = True  # Enable Rasa NLU
RASA_SERVER_URL = "http://localhost:5005"
```

---

## 🧪 Testing

### Test Rasa NLU

```bash
# Test intent classification
rasa shell nlu

# Type messages to see what Rasa detects
> show me vegetarian food
# Output: Intent: search_menu, Entities: dietary_preference=vegetarian
```

### Test Full Flow

```bash
# Interactive testing
rasa shell

# Or test via API
curl -X POST http://localhost:5005/webhooks/rest/webhook \
  -H "Content-Type: application/json" \
  -d '{"sender": "test", "message": "hello"}'
```

---

## 📊 Monitoring

### Check Rasa Logs

```bash
# Action server logs
tail -f rasa_actions.log

# Rasa server logs
tail -f rasa.log
```

### Check Intent Confidence

In `actions/nlp_processor.py`, Rasa returns confidence scores:

```python
logger.info(f"Rasa classified: {result.intent} (confidence: {result.confidence:.2f})")
```

Low confidence (<0.6) may indicate:
- Need more training examples
- Ambiguous user message
- Intent not in training data

---

## 🎨 Customizing LLM Responses

Edit `actions/response_generator.py`:

```python
prompt = PromptTemplate(
    template="""You are a friendly food ordering chatbot.
    
    RULES:
    - Be conversational and use emojis
    - Keep responses concise
    - Always show prices in XAF
    - Suggest next actions
    
    User said: {user_message}
    Intent: {intent}
    Data: {data}
    
    Generate a natural response."""
)
```

---

## 🐛 Troubleshooting

### Issue: Rasa not detecting intents correctly

**Solution**: Add more training examples in `nlu.yml` and retrain

### Issue: Action server not connecting

**Solution**: Check `endpoints.yml` has correct URL:
```yaml
action_endpoint:
  url: "http://localhost:5055/webhook"
```

### Issue: LLM responses are generic

**Solution**: Provide more context in the prompt (see `response_generator.py`)

---

## 🔄 Migration from Old System

Your old system had manual rules in `nlp_processor._process_with_rules()`. 

**Before** (Manual Rules):
```python
if "vegetarian" in msg_lower:
    entities["dietary_preference"] = "vegetarian"
if "pizza" in msg_lower:
    return IntentClassification("search_menu", entities, 0.7)
```

**After** (Rasa NLU):
```yaml
# Just add training examples in nlu.yml
- intent: search_menu
  examples: |
    - show me vegetarian pizza
    - I want vegetarian food
```

Rasa learns the patterns automatically!

---

## 📈 Performance Tips

1. **Add more training examples**: 20-50 examples per intent is ideal
2. **Use entity synonyms**: Map variations to canonical forms
3. **Monitor confidence scores**: Retrain if consistently low
4. **Cache LLM responses**: For common queries (optional)

---

## 🎯 Summary

✅ **Rasa handles**: Intent detection, entity extraction, conversation flow  
✅ **LLM handles**: Natural response generation  
✅ **IntentHandler handles**: Business logic (cart, orders, search)  
✅ **No manual rules**: Just train Rasa with examples  

This gives you the reliability of Rasa with the natural language quality of LLMs!
