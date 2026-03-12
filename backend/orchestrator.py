from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
import operator

class AgentState(TypedDict):
    marketing_data: dict
    sales_data: dict
    product_data: dict
    icp: dict
    marketing_result: dict
    sales_result: dict
    product_result: dict
    alignment: dict
    root_cause: str
    trend_analysis: str
    simulation_scenario: str
    simulation_result: str
    drift_prediction: dict

def marketing_node(state: AgentState):
    from agents import MarketingAgent
    import pandas as pd
    
    agent = MarketingAgent(pd.DataFrame(state["marketing_data"]), state["icp"])
    result = agent.analyze()
    return {"marketing_result": result}

def sales_node(state: AgentState):
    from agents import SalesAgent
    import pandas as pd
    
    agent = SalesAgent(pd.DataFrame(state["sales_data"]), state["icp"])
    result = agent.analyze()
    return {"sales_result": result}

def product_node(state: AgentState):
    from agents import ProductAgent
    import pandas as pd
    
    agent = ProductAgent(pd.DataFrame(state["product_data"]), state["icp"])
    result = agent.analyze()
    return {"product_result": result}

def strategy_node(state: AgentState):
    from agents import StrategyAgent
    import os
    
    strategy = StrategyAgent(
        state["marketing_result"],
        state["sales_result"],
        state["product_result"],
        state["icp"],
        os.getenv("GROQ_API_KEY", "")
    )
    
    full_analysis = strategy.run_full_analysis()
    return {
        "alignment": full_analysis["alignment"],
        "root_cause": full_analysis["root_cause"]
    }

def trend_analysis_node(state: AgentState):
    from agents import StrategyAgent
    import os
    
    strategy = StrategyAgent(
        state["marketing_result"],
        state["sales_result"],
        state["product_result"],
        state["icp"],
        os.getenv("GROQ_API_KEY", "")
    )
    
    prompt = f"""
Analyze the following ICP alignment trends across all agents:

Marketing Trend: {state['marketing_result'].get('weekly_trend', [])}
Sales Trend: {state['sales_result'].get('weekly_trend', [])}
Product Trend: {state['product_result'].get('weekly_trend', [])}

Current Alignment:
- Marketing: {state['alignment']['scores']['marketing']}%
- Sales: {state['alignment']['scores']['sales']}%
- Product: {state['alignment']['scores']['product']}%
- Overall: {state['alignment']['overall']}% ({state['alignment']['status']})

Provide:
1. Deep trend insights across all 3 agents
2. Hidden patterns in the data
3. Predictive recommendations for next 4 weeks
4. Strategic actions to improve alignment

Be detailed and actionable. Limit to 300 words.
"""
    
    analysis = strategy._call_groq(prompt)
    return {"trend_analysis": analysis}

def simulation_node(state: AgentState):
    from agents import StrategyAgent
    import os
    
    if not state.get("simulation_scenario"):
        return {"simulation_result": ""}
    
    strategy = StrategyAgent(
        state["marketing_result"],
        state["sales_result"],
        state["product_result"],
        state["icp"],
        os.getenv("GROQ_API_KEY", "")
    )
    
    result = strategy.simulate_scenario(state["simulation_scenario"], state["alignment"])
    return {"simulation_result": result}

def build_orchestration_graph():
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("marketing", marketing_node)
    workflow.add_node("sales", sales_node)
    workflow.add_node("product", product_node)
    workflow.add_node("strategy", strategy_node)
    workflow.add_node("trend_analysis", trend_analysis_node)
    workflow.add_node("simulation", simulation_node)
    
    # Set entry point
    workflow.set_entry_point("marketing")
    
    # Add edges for parallel execution
    workflow.add_edge("marketing", "sales")
    workflow.add_edge("sales", "product")
    workflow.add_edge("product", "strategy")
    workflow.add_edge("strategy", END)
    
    return workflow.compile()

# Separate graphs for specific tasks
def build_trend_analysis_graph():
    workflow = StateGraph(AgentState)
    
    workflow.add_node("trend_analysis", trend_analysis_node)
    workflow.set_entry_point("trend_analysis")
    workflow.add_edge("trend_analysis", END)
    
    return workflow.compile()

def build_simulation_graph():
    workflow = StateGraph(AgentState)
    
    workflow.add_node("simulation", simulation_node)
    workflow.set_entry_point("simulation")
    workflow.add_edge("simulation", END)
    
    return workflow.compile()
