import streamlit as st
from openai import OpenAI
import os

# Set page configuration
st.set_page_config(
    page_title="Podsumowanie Notatek z Wizyty",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)

def load_text_file(filename):
    """Load text content from a file in the visit_notes_data folder"""
    try:
        file_path = os.path.join("visit_notes_data", filename)
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read().strip()
    except FileNotFoundError:
        st.error(f"Nie można znaleźć pliku: {filename}")
        return ""
    except Exception as e:
        st.error(f"Błąd podczas wczytywania pliku {filename}: {str(e)}")
        return ""

def save_text_file(filename, content):
    """Save text content to a file in the visit_notes_data folder"""
    try:
        file_path = os.path.join("visit_notes_data", filename)
        with open(file_path, 'w', encoding='utf-8') as file:
            file.write(content)
        return True, "Zapisano pomyślnie!"
    except Exception as e:
        return False, f"Błąd podczas zapisywania: {str(e)}"

def generate_summary(client, model, system_prompt, user_prompt, example1_input, example1_output, example2_input, example2_output, new_input, additional_notes=""):
    """Generate visit summary using two-shot prompting"""
    try:
        # Construct the full prompt with examples
        full_user_prompt = f"""Oto przykłady formatowania notatek z wizyt:

PRZYKŁAD 1:
Wejście: {example1_input}

Oczekiwane wyjście: {example1_output}

PRZYKŁAD 2:
Wejście: {example2_input}

Oczekiwane wyjście: {example2_output}

NOWA NOTATKA DO SFORMATOWANIA:
{new_input}"""

        if additional_notes.strip():
            full_user_prompt += f"\n\nDodatkowe uwagi lekarza: {additional_notes}"

        full_user_prompt += "\n\nSformatuj powyższą notatkę zgodnie z wzorem z przykładów:"

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": full_user_prompt}
            ],
            max_tokens=800,
            temperature=0.3
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        return f"Błąd podczas generowania podsumowania: {str(e)}"

# App title
st.title("🩺 Podsumowanie Notatek z Wizyty")
st.markdown("Formatowanie notatek z wizyt lekarskich zgodnie z preferencjami lekarza")

# Initialize session state
if "generated_summary" not in st.session_state:
    st.session_state.generated_summary = ""
if "show_prompts" not in st.session_state:
    st.session_state.show_prompts = True
if "show_examples" not in st.session_state:
    st.session_state.show_examples = True

# Sidebar for API configuration
with st.sidebar:
    st.header("⚙️ Konfiguracja")
    
    # OpenAI API Key input
    api_key = st.text_input(
        "Klucz API OpenAI",
        type="password",
        help="Wprowadź swój klucz API OpenAI"
    )
    
    # Model selection
    model_choice = st.selectbox(
        "Wybierz Model",
        options=["gpt-4o-mini", "gpt-4o"],
        index=0,
        help="Wybierz model AI do generowania podsumowań"
    )
    
    st.divider()
    
    # Instructions
    st.markdown("### 📋 Instrukcja Użycia")
    st.markdown("""
    1. **Wprowadź klucz API OpenAI** powyżej
    2. **Wybierz model** (4o-mini jest szybszy i tańszy)
    3. **Skonfiguruj prompty** systemowy i użytkownika
    4. **Dodaj dwa przykłady** formatowania notatek
    5. **Wklej nową notatkę** do przeformatowania
    6. **Dodaj uwagi** jeśli potrzebne
    7. **Kliknij Generuj** aby utworzyć podsumowanie
    """)
    
    st.divider()
    
    st.markdown("### 💡 Wskazówki")
    st.markdown("""
    - Używaj konkretnych przykładów formatowania
    - Bądź konsekwentny w strukturze przykładów
    - Dodawaj dodatkowe uwagi jeśli AI coś pominęło
    - Używaj niskiej temperatury dla spójności
    - Przykłady powinny pokazać pożądany styl i format
    - **Zapisuj zmiany** przyciskami 💾 aby były trwałe
    """)

# Main content area
if not api_key:
    st.warning("⚠️ Proszę wprowadzić klucz API OpenAI w panelu bocznym aby rozpocząć.")
    st.info("Klucz API można uzyskać na [stronie OpenAI](https://platform.openai.com/api-keys)")
else:
    # Initialize OpenAI client
    try:
        client = OpenAI(api_key=api_key)
    except Exception as e:
        st.error(f"Błąd inicjalizacji klienta OpenAI: {str(e)}")
        st.stop()

    # Load prompts and examples from files - ALWAYS loaded regardless of visibility
    system_prompt_loaded = load_text_file("system_prompt.txt")
    user_prompt_loaded = load_text_file("user_prompt.txt")
    example1_input_loaded = load_text_file("example1_input.txt")
    example1_output_loaded = load_text_file("example1_output.txt")
    example2_input_loaded = load_text_file("example2_input.txt")
    example2_output_loaded = load_text_file("example2_output.txt")

    # First Row - System and User Prompts (Collapsible with arrow)
    prompt_arrow = "▼" if st.session_state.show_prompts else "►"
    if st.button(f"{prompt_arrow} **Konfiguracja Promptów AI**", key="prompts_toggle", help="Kliknij aby rozwinąć/zwinąć sekcję"):
        st.session_state.show_prompts = not st.session_state.show_prompts
        st.rerun()
    
    # ALWAYS create the text areas - visibility controlled by container
    col_system, col_user = st.columns(2)
    
    with col_system:
        if st.session_state.show_prompts:
            st.markdown("**Prompt Systemowy**")
        system_prompt = st.text_area(
            "System Prompt",
            value=system_prompt_loaded,
            height=150,
            help="Zdefiniuj rolę AI i podejście do formatowania notatek",
            label_visibility="collapsed",
            key="system_prompt_area"
        )
        
        # Save button for system prompt
        if st.session_state.show_prompts and st.button("💾 Zapisz", key="save_system_prompt", help="Zapisz zmiany w prompt systemowy"):
            success, message = save_text_file("system_prompt.txt", system_prompt)
            if success:
                st.success(message)
            else:
                st.error(message)
    
    with col_user:
        if st.session_state.show_prompts:
            st.markdown("**Szablon Promptu Użytkownika**")
        user_prompt = st.text_area(
            "User Prompt",
            value=user_prompt_loaded,
            height=150,
            help="Instrukcje dotyczące formatowania notatek",
            label_visibility="collapsed",
            key="user_prompt_area"
        )
        
        # Save button for user prompt
        if st.session_state.show_prompts and st.button("💾 Zapisz", key="save_user_prompt", help="Zapisz zmiany w prompt użytkownika"):
            success, message = save_text_file("user_prompt.txt", user_prompt)
            if success:
                st.success(message)
            else:
                st.error(message)
    
    # Hide the entire prompts section visually when collapsed
    if not st.session_state.show_prompts:
        st.markdown("""
        <style>
        div[data-testid="stTextArea"]:has(textarea[aria-label="System Prompt"]),
        div[data-testid="stTextArea"]:has(textarea[aria-label="User Prompt"]) {
            display: none;
        }
        </style>
        """, unsafe_allow_html=True)
    
    if st.session_state.show_prompts:
        st.divider()

    # Second Row - Examples (Collapsible with arrow)
    examples_arrow = "▼" if st.session_state.show_examples else "►"
    if st.button(f"{examples_arrow} **Przykłady Formatowania (Two-Shot Learning)**", key="examples_toggle", help="Kliknij aby rozwinąć/zwinąć sekcję"):
        st.session_state.show_examples = not st.session_state.show_examples
        st.rerun()
    
    # ALWAYS create the example text areas - visibility controlled by container
    col_example1, col_example2 = st.columns(2)
    
    with col_example1:
        if st.session_state.show_examples:
            st.markdown("**Przykład 1**")
            st.markdown("*Notatka wejściowa:*")
        example1_input = st.text_area(
            "Example 1 Input",
            value=example1_input_loaded,
            height=120,
            help="Przykład surowej notatki do sformatowania",
            label_visibility="collapsed",
            key="example1_input_area"
        )
        
        # Save button for example 1 input
        if st.session_state.show_examples and st.button("💾 Zapisz", key="save_example1_input", help="Zapisz zmiany w przykład 1 wejście"):
            success, message = save_text_file("example1_input.txt", example1_input)
            if success:
                st.success(message)
            else:
                st.error(message)
        
        if st.session_state.show_examples:
            st.markdown("*Oczekiwane wyjście:*")
        example1_output = st.text_area(
            "Example 1 Output",
            value=example1_output_loaded,
            height=120,
            help="Przykład sformatowanej notatki",
            label_visibility="collapsed",
            key="example1_output_area"
        )
        
        # Save button for example 1 output
        if st.session_state.show_examples and st.button("💾 Zapisz", key="save_example1_output", help="Zapisz zmiany w przykład 1 wyjście"):
            success, message = save_text_file("example1_output.txt", example1_output)
            if success:
                st.success(message)
            else:
                st.error(message)
    
    with col_example2:
        if st.session_state.show_examples:
            st.markdown("**Przykład 2**")
            st.markdown("*Notatka wejściowa:*")
        example2_input = st.text_area(
            "Example 2 Input",
            value=example2_input_loaded,
            height=120,
            help="Drugi przykład surowej notatki",
            label_visibility="collapsed",
            key="example2_input_area"
        )
        
        # Save button for example 2 input
        if st.session_state.show_examples and st.button("💾 Zapisz", key="save_example2_input", help="Zapisz zmiany w przykład 2 wejście"):
            success, message = save_text_file("example2_input.txt", example2_input)
            if success:
                st.success(message)
            else:
                st.error(message)
        
        if st.session_state.show_examples:
            st.markdown("*Oczekiwane wyjście:*")
        example2_output = st.text_area(
            "Example 2 Output",
            value=example2_output_loaded,
            height=120,
            help="Drugi przykład sformatowanej notatki",
            label_visibility="collapsed",
            key="example2_output_area"
        )
        
        # Save button for example 2 output
        if st.session_state.show_examples and st.button("💾 Zapisz", key="save_example2_output", help="Zapisz zmiany w przykład 2 wyjście"):
            success, message = save_text_file("example2_output.txt", example2_output)
            if success:
                st.success(message)
            else:
                st.error(message)
    
    # Hide the entire examples section visually when collapsed
    if not st.session_state.show_examples:
        st.markdown("""
        <style>
        div[data-testid="stTextArea"]:has(textarea[aria-label="Example 1 Input"]),
        div[data-testid="stTextArea"]:has(textarea[aria-label="Example 1 Output"]),
        div[data-testid="stTextArea"]:has(textarea[aria-label="Example 2 Input"]),
        div[data-testid="stTextArea"]:has(textarea[aria-label="Example 2 Output"]) {
            display: none;
        }
        </style>
        """, unsafe_allow_html=True)
    
    if st.session_state.show_examples:
        st.divider()

    # Third Row - Input and Output
    st.subheader("📝 Formatowanie Nowej Notatki")
    
    col_input, col_output = st.columns(2)
    
    with col_input:
        st.markdown("**Nowa Notatka do Sformatowania**")
        
        new_input = st.text_area(
            "New Input",
            placeholder="Wklej tutaj surową notatkę z wizyty do sformatowania...",
            height=200,
            help="Notatka z transkrypcji lub surowe notatki lekarza",
            label_visibility="collapsed"
        )
        
        st.markdown("**Dodatkowe Uwagi Lekarza** *(opcjonalnie)*")
        additional_notes = st.text_area(
            "Additional Notes",
            placeholder="Jeśli AI nie wychwycił ważnych informacji, dodaj je tutaj...",
            height=80,
            help="Dodatkowe informacje które AI mógł pominąć",
            label_visibility="collapsed"
        )
        
        # Generation button and settings
        st.markdown("---")
        if st.button("🚀 Generuj Podsumowanie", type="primary", use_container_width=True):
            if new_input.strip():
                with st.spinner("Generowanie podsumowania..."):
                    # ALWAYS use current text box values regardless of visibility
                    generated_summary = generate_summary(
                        client, model_choice, 
                        system_prompt, user_prompt,
                        example1_input, example1_output, 
                        example2_input, example2_output,
                        new_input, additional_notes
                    )
                    st.session_state.generated_summary = generated_summary
                    st.rerun()
            else:
                st.error("Proszę wprowadzić notatkę do sformatowania.")
        
        # Generation settings info
        st.markdown("**Ustawienia Generowania:**")
        st.markdown(f"**Model:** {model_choice}")
        st.markdown(f"**Max Tokens:** 800")
        st.markdown(f"**Temperature:** 0.3 (niska dla spójności)")
        
        # Estimated cost
        if model_choice == "gpt-4o-mini":
            st.markdown("**Szacowany Koszt:** ~$0.01 za podsumowanie")
        else:
            st.markdown("**Szacowany Koszt:** ~$0.05 za podsumowanie")
    
    with col_output:
        st.markdown("**Sformatowane Podsumowanie**")
        
        if st.session_state.generated_summary:
            # Show generated summary in editable text area
            summary_content = st.text_area(
                "Summary Content",
                value=st.session_state.generated_summary,
                height=280,
                help="Możesz edytować wygenerowane podsumowanie",
                label_visibility="collapsed"
            )
            
            # Action buttons
            col_btn1, col_btn2 = st.columns(2)
            
            with col_btn1:
                if st.button("🔄 Regeneruj", help="Wygeneruj nowe podsumowanie"):
                    if new_input.strip():
                        with st.spinner("Generowanie nowego podsumowania..."):
                            # ALWAYS use current text box values regardless of visibility
                            new_summary = generate_summary(
                                client, model_choice,
                                system_prompt, user_prompt,
                                example1_input, example1_output,
                                example2_input, example2_output,
                                new_input, additional_notes
                            )
                            st.session_state.generated_summary = new_summary
                            st.rerun()
            
            with col_btn2:
                if st.button("📋 Kopiuj", help="Skopiuj podsumowanie"):
                    st.code(summary_content, language=None)
                    st.success("Podsumowanie gotowe do skopiowania! 👆")
        
        else:
            st.text_area(
                "Summary Content",
                placeholder="Sformatowane podsumowanie pojawi się tutaj po kliknięciu 'Generuj Podsumowanie'...",
                height=280,
                disabled=True,
                help="Kliknij 'Generuj Podsumowanie' aby utworzyć sformatowaną notatkę",
                label_visibility="collapsed"
            )

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: #666; font-size: 0.9em;'>
    <p>Podsumowanie Notatek z Wizyty | Zasilane przez OpenAI | Stworzone w Streamlit</p>
    <p>🩺 Profesjonalne formatowanie notatek medycznych</p>
</div>
""", unsafe_allow_html=True)