from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from finance_ai.rag.embed import embed
from finance_ai.rag.store import get_collection

CHUNK_SIZE = 512
CHUNK_OVERLAP = 64


def chunk_text(text: str, source: str) -> list[dict]:
    chunks = []
    start = 0
    while start < len(text):
        body = text[start : start + CHUNK_SIZE]
        chunk_id = hashlib.sha256(f"{source}:{start}:{body}".encode()).hexdigest()[:16]
        chunks.append(
            {
                "chunk_id": chunk_id,
                "text": body,
                "source": source,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def ingest(text: str, source: str) -> int:
    chunks = chunk_text(text, source)
    collection = get_collection()
    vectors = embed([c["text"] for c in chunks])
    collection.upsert(
        ids=[c["chunk_id"] for c in chunks],
        embeddings=vectors,
        documents=[c["text"] for c in chunks],
        metadatas=[{k: v for k, v in c.items() if k != "text"} for c in chunks],
    )
    return len(chunks)


LAW_NAME_MAP = {
    "자본시장과 금융투자업에 관한 법률": "Capital_Markets_Act",
    "자본시장과 금융투자업에 관한 법률 시행령": "Capital_Markets_Act_Decree",
    "가상자산 이용자 보호 등에 관한 법률": "Virtual_Asset_User_Protection_Act",
    "온라인투자연계금융업 및 이용자 보호에 관한 법률": "Online_Investment_Linked_Finance_Act",
    "개인정보 보호법": "Personal_Information_Protection_Act",
    "금융소비자 보호에 관한 법률": "Financial_Consumer_Protection_Act",
    "신용정보의 이용 및 보호에 관한 법률": "Credit_Information_Act",
    "특정 금융거래정보의 보고 및 이용 등에 관한 법률": "Specific_Financial_Information_Act",
    "전자금융거래법": "Electronic_Financial_Transactions_Act",
    "유사수신행위의 규제에 관한 법률": "Regulation_of_Conducting_Underwriting_Business_Without_Permission_Act",
    "여신전문금융업법": "Specialized_Credit_Finance_Business_Act",
    "대부업 등의 등록 및 금융이용자 보호에 관한 법률": "Act_on_Registration_of_Credit_Business_and_Protection_of_Finance_Users",
    "은행법": "Banking_Act",
}


def _clean_str(val) -> str:
    if val is None:
        return ""
    if isinstance(val, list):
        return "\n".join([_clean_str(item) for item in val]).strip()
    if isinstance(val, dict):
        return "\n".join([_clean_str(v) for v in val.values()]).strip()
    return str(val).strip()


def _assemble_jomun_content(jomun: dict) -> str:
    content_parts = []
    base_content = _clean_str(jomun.get("조문내용"))
    if base_content:
        content_parts.append(base_content)
        
    hang_list = jomun.get("항")
    if hang_list:
        if isinstance(hang_list, dict):
            hang_list = [hang_list]
        for hang in hang_list:
            if not isinstance(hang, dict):
                continue
            hang_content = _clean_str(hang.get("항내용"))
            if hang_content and hang_content not in base_content:
                content_parts.append(hang_content)
                
            ho_list = hang.get("호")
            if ho_list:
                if isinstance(ho_list, dict):
                    ho_list = [ho_list]
                for ho in ho_list:
                    if not isinstance(ho, dict):
                        continue
                    ho_content = _clean_str(ho.get("호내용"))
                    if ho_content and ho_content not in hang_content:
                        content_parts.append(ho_content)
                        
                    mok_list = ho.get("목")
                    if mok_list:
                        if isinstance(mok_list, dict):
                            mok_list = [mok_list]
                        for mok in mok_list:
                            if not isinstance(mok, dict):
                                continue
                            mok_content = _clean_str(mok.get("목내용"))
                            if mok_content and mok_content not in ho_content:
                                content_parts.append(mok_content)
                                
    return "\n".join(content_parts)


def ingest_law_json(law_json: dict) -> int:
    """Parses a raw law JSON from DRF API, structures it into jomun-level texts,
    chunks them, and inserts them into ChromaDB.
    Returns the total number of chunks ingested.
    """
    law_data = law_json.get("법령", {})
    basic_info = law_data.get("기본정보", {})
    law_name_ko = basic_info.get("법령명_한글") or basic_info.get("법령명한글") or "Unknown_Act"
    
    law_key = LAW_NAME_MAP.get(law_name_ko, law_name_ko.replace(" ", "_"))
    
    jomun_list = law_data.get("조문", {}).get("조문단위", [])
    if not isinstance(jomun_list, list):
        if isinstance(jomun_list, dict):
            jomun_list = [jomun_list]
        else:
            jomun_list = []
            
    all_chunks = []
    for jomun in jomun_list:
        jomun_no = jomun.get("조문번호", "")
        jomun_title = jomun.get("조문제목")
        jomun_content = _assemble_jomun_content(jomun)
        
        if not jomun_content:
            continue
            
        clean_content = "\n".join([line.strip() for line in jomun_content.split("\n") if line.strip()])
        title_str = f" ({jomun_title})" if jomun_title else ""
        formatted_text = f"[{law_name_ko} 제{jomun_no}조{title_str}]\n{clean_content}"
        
        source_id = f"{law_key}_Art_{jomun_no}"
        chunks = chunk_text(formatted_text, source=source_id)
        all_chunks.extend(chunks)
        
    if not all_chunks:
        return 0
        
    collection = get_collection()
    texts = [c["text"] for c in all_chunks]
    vectors = embed(texts)
    collection.upsert(
        ids=[c["chunk_id"] for c in all_chunks],
        embeddings=vectors,
        documents=texts,
        metadatas=[{k: v for k, v in c.items() if k != "text"} for c in all_chunks],
    )
    
    return len(all_chunks)

