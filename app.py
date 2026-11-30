import json
import os
import streamlit as st
from labfix.config import ROOT
from labfix.documents import load_documents

st.set_page_config(page_title='LabFix AI', layout='wide')
st.title('LabFix AI')
view = st.sidebar.radio('View', ['Assistant', 'Knowledge Library', 'Evaluation'])

@st.cache_resource
def get_pipeline(device, revision):
    from labfix.pipeline import Pipeline
    return Pipeline(device=device, revision=revision or None)

if view == 'Assistant':
    question = st.text_area('What development problem are you facing?')
    compare = st.checkbox('Compare with baseline')
    k = st.number_input('Evidence chunks', min_value=1, max_value=20, value=5)
    if st.button('Ask') and question.strip():
        try:
            pipe = get_pipeline(os.getenv('LABFIX_DEVICE', 'cpu'), os.getenv('LABFIX_EMBEDDING_REVISION', ''))
            with st.spinner('Retrieving and generating...'):
                result = pipe.answer(question, True, int(k))
                baseline = pipe.answer(question, False, int(k)) if compare else None
            st.subheader('Grounded answer')
            st.write(result['answer'])
            if not result['citations']['valid']:
                st.warning('Citations are missing or contain IDs outside the retrieved evidence. Review the answer against the sources.')
            if baseline:
                st.subheader('Baseline answer (no retrieved context)')
                st.write(baseline['answer'])
            with st.expander('Evidence', expanded=True):
                for chunk in result['evidence']:
                    meta = chunk['metadata']
                    st.markdown(f"**{chunk['rank']}. [{meta['title']}]({meta['url']})** · `{meta['id']}` · cosine {chunk['similarity']:.3f}")
                    st.text(chunk['text'])
        except (RuntimeError, ValueError, OSError) as exc:
            st.error(str(exc))
elif view == 'Knowledge Library':
    try:
        documents = load_documents()
        st.write(f'{len(documents)} verified documents')
        for meta, _ in documents:
            st.markdown(f"- [{meta['title']}]({meta['url']}) — {meta['topic']} · `{meta['id']}` · {meta['license']}")
    except (ValueError, OSError) as exc:
        st.error(str(exc))
else:
    path = ROOT / 'evaluation/results.json'
    if not path.exists():
        st.info('No saved evaluation results yet. Run the evaluation after model setup.')
    else:
        results = json.loads(path.read_text(encoding='utf-8'))
        st.json(results)
