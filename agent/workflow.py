from typing import TypedDict
from pydantic import ValidationError
from agent.parser import parse, Clarification
from engines.commercial import quote
from database.seed_data import DB

class State(TypedDict, total=False):
    text: str
    rfq: dict
    status: str
    message: str
    result: dict
    trace: list[str]

def build_agent(llm=None,path=DB):
    from langgraph.graph import StateGraph, START, END
    def extract(s):
        try:
            rfq=parse(s['text'],llm).model_dump()
            return dict(rfq=rfq,status='PARSED',trace=['RFQ extracted and validated'])
        except (Clarification,ValidationError,ValueError):
            return dict(status='CLARIFICATION',message='Please provide valid SKU, quantity, destination, target price (optional), advance and credit days. Use the sample or JSON format.',trace=['Input validation stopped processing'])
        except Exception:
            return dict(status='ERROR',message='RFQ extraction unavailable. Try validated JSON input.',trace=['Extraction failed safely'])
    def calculate(s):
        try:
            r=quote(**s['rfq'],path=path)
            return dict(status=r['status'],result=r,trace=s['trace']+['Commercial engine executed','Policy decision: '+r['status']])
        except Exception:
            return dict(status='ERROR',message='Commercial engine unavailable; no quote issued.',trace=s['trace']+['Commercial calculation failed safely'])
    g=StateGraph(State); g.add_node('extract',extract); g.add_node('calculate',calculate)
    g.add_edge(START,'extract'); g.add_conditional_edges('extract',lambda s:'calculate' if s['status']=='PARSED' else 'stop',{'calculate':'calculate','stop':END}); g.add_edge('calculate',END)
    return g.compile()
