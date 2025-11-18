from django.shortcuts import render
from django.http import JsonResponse
from openai import OpenAI
import os

# --- API Configuration ---

def get_ai_client():
    """
    Initializes the OpenAI-compatible client.
    We need both an API KEY and a BASE URL (endpoint).
    """
    api_key = "sk-c929e6af8d214de2af74b31c4324dde6"
    base_url = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1" # Crucial for switching providers

    if not api_key or not base_url:
        return None, "Eroare: Variabilele LLM_API_KEY sau LLM_BASE_URL nu sunt setate."
    
    try:
        client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )
        return client, None
    except Exception as e:
        return None, f"Eroare la inițializarea clientului AI: {e}"

# --- Core Logic ---

def generate_description_logic(
    product_name, 
    characteristics_list, 
    keywords=None, 
    paragraph_count='3', 
    paragraph_length='mediu', 
    include_titles=True,
    personality='profesionist',
    include_cta=True,
    include_emojis=False,
    list_characteristics=False
):
    """
    Generates description using an OpenAI-compatible endpoint (e.g. Qwen via OpenRouter).
    """
    
    # 1. Initialize Client
    client, error = get_ai_client()
    if error:
        return error

    # 2. Define Model Name 
    # (This depends on your provider. For OpenRouter, it might be 'alibaba/qwen-turbo')
    MODEL_NAME = "qwen-turbo"

    formatted_features = "\n".join(f"- {item}" for item in characteristics_list)
    
    # 3. Build Instructions (Same logic as before)
    personality_map = {
        'profesionist': "Tonul trebuie să fie profesionist, formal și de încredere.",
        'prietenos': "Tonul trebuie să fie prietenos, apropiat și casual.",
        'entuziast': "Tonul trebuie să fie foarte entuziast, persuasiv și plin de energie.",
        'tehnic': "Tonul trebuie să fie tehnic, informativ și precis.",
        'amuzant': "Tonul trebuie să fie plin de umor și spiritual."
    }
    personality_instruction = personality_map.get(personality, "Ton profesionist.")

    keyword_instruction = ""
    if keywords:
        keyword_list = ", ".join(keywords)
        keyword_instruction = f"Includeți natural: {keyword_list}."

    if include_titles:
        title_instruction = "Include subtitluri atractive (text simplu, nu Markdown)."
    else:
        title_instruction = "NU include subtitluri."

    length_map = {
        'scurt': 'Paragrafe scurte (2-3 propoziții).',
        'mediu': 'Paragrafe medii (4-5 propoziții).',
        'lung': 'Paragrafe lungi și detaliate.'
    }
    length_instruction = length_map.get(paragraph_length, 'Lungime medie.')
    
    paragraph_count_instruction = f"Exact {paragraph_count} paragrafe."

    if include_cta:
        cta_instruction = "Încheie cu un CTA puternic."
    else:
        cta_instruction = "FĂRĂ CTA la final."

    if include_emojis:
        emoji_instruction = "Folosește emoji-uri relevante."
    else:
        emoji_instruction = "NU folosi emoji-uri."

    if list_characteristics:
        listing_instruction = "Listează caracteristicile cu liniuțe după primul paragraf."
    else:
        listing_instruction = "Integrează caracteristicile în text, nu face liste."

    # 4. Construct Messages
    system_prompt = f"""
    Ești un copywriter expert în e-commerce pentru piața din România.
    Obiectiv: Scrie o descriere de produs convingătoare.
    REGULI STRICTE:
    1. Răspunde doar în Română.
    2. Nu folosi Markdown (fără **, ##). Text simplu.
    """

    user_prompt = f"""
    Produs: {product_name}
    Caracteristici:
    {formatted_features}

    Cerințe:
    1. {personality_instruction}
    2. {paragraph_count_instruction}
    3. {length_instruction}
    4. {title_instruction}
    5. {listing_instruction}
    6. {emoji_instruction}
    7. {keyword_instruction}
    8. {cta_instruction}
    """

    # 5. Call API
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7, # Adjust creativity
        )
        
        content = response.choices[0].message.content
        
        # Post-processing cleanup
        clean_text = content.replace('**', '').replace('##', '').replace('#', '')
        if not list_characteristics:
             clean_text = clean_text.replace('* ', '')

        return clean_text

    except Exception as e:
        return f"Eroare API ({MODEL_NAME}): {e}"

# --- View ---

def generate_description_view(request):
    
    # Check configuration on GET to show error early if needed
    client, api_error = get_ai_client()
    context = {'result': None, 'api_error': api_error}
    
    if request.method == 'GET':
        return render(request, 'describer/generator_form.html', context)
        
    if request.method == 'POST':
        if api_error:
            return JsonResponse({'description': api_error})
            
        # Get Inputs
        product_name = request.POST.get('product_name')
        characteristics_raw = request.POST.get('characteristics', '').strip()
        keywords_raw = request.POST.get('keywords', '').strip()
        
        # Get Options
        paragraph_count = request.POST.get('paragraph_count', '3')
        paragraph_length = request.POST.get('paragraph_length', 'mediu')
        include_titles = request.POST.get('include_titles') == 'on'
        personality = request.POST.get('personality', 'profesionist')
        include_cta = request.POST.get('include_cta') == 'on'
        include_emojis = request.POST.get('include_emojis') == 'on'
        list_characteristics = request.POST.get('list_characteristics') == 'on'
        
        # Process Lists
        characteristics_list = [c.strip() for c in characteristics_raw.split('\n') if c.strip()]
        keywords_list = [k.strip() for k in keywords_raw.split(',') if k.strip()]
        
        if not product_name or not characteristics_list:
            return JsonResponse({'description': "Eroare: Lipsesc date esențiale."})

        # Call Logic
        try:
            description = generate_description_logic(
                product_name, characteristics_list, keywords_list,
                paragraph_count, paragraph_length, include_titles,
                personality, include_cta, include_emojis, list_characteristics
            )
            return JsonResponse({'description': description})
        except Exception as e:
            return JsonResponse({'description': f"Eroare server: {e}"})
    
    return render(request, 'describer/generator_form.html', context)