import os
import json
import yaml
from crewai import Agent, Task, Crew, Process, LLM
from dotenv import load_dotenv

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

TRAVEL_PLAN_SCHEMA = {
    "destination": "string",
    "duration": "number",
    "budget": "number",
    "itinerary": [
        {
            "day": "number",
            "activities": [
                {
                    "name": "string",
                    "details": "string",
                    "travel": "string",
                    "estimated_cost": "number"
                }
            ]
        }
    ],
    "cost_breakdown": {
        "flights": "number",
        "accommodation": "number", 
        "local_transportation": "number",
        "food_and_drinks": "number",
        "activities_total": "number",
        "miscellaneous": "number"
    },
    "total_estimated_cost": "number",
    "recommended_hotels_activities": [
        {
            "name": "string",
            "type": "string",
            "details": "string"
        }
    ],
    "cost_saving_tips": ["string"]
}

JSON_SCHEMA_STR = json.dumps(TRAVEL_PLAN_SCHEMA, indent=2)

def load_config(path: str = "crew_config.yaml"):
    """Load YAML configuration file."""
    with open(path, "r") as f:
        return yaml.safe_load(f)

def create_travel_crew(destination: str, duration: int, budget: float):
    """Create and configure the travel planning crew."""
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY environment variable is required.")
    
    config = load_config()
    
    # JSON format instruction for budget agent
    format_instruction = (
        f"CRITICAL: Your final output must be valid JSON matching this exact schema:\n"
        f"{JSON_SCHEMA_STR}\n\n"
        f"Rules:\n"
        f"- Return ONLY the JSON object, no additional text\n"
        f"- Use exact key names as shown in schema\n"
        f"- Ensure all numbers are valid (no strings for numeric fields)\n"
        f"- Include all required fields"
    )
    
    # Create agents
    agents = {}
    for agent_config in config["agents"]:
        llm_config = agent_config.get("llm", {})
        llm = LLM(
            model=llm_config.get("model", "gpt-4o-mini"),
            temperature=llm_config.get("temperature", 0.7),
            api_key=OPENAI_API_KEY
        )
        
        # Format goal with parameters
        goal = agent_config["goal"].format(
            destination=destination,
            duration=duration, 
            budget=budget
        )
        
        # Add format instruction to budget agent
        if agent_config["id"] == "budget_agent":
            goal += f"\n\n{format_instruction}"
        
        agent = Agent(
            role=agent_config["role"],
            goal=goal,
            name=agent_config.get("name", agent_config["id"]),
            backstory=agent_config["backstory"],
            llm=llm,
            verbose=agent_config.get("verbose", False),
            allow_delegation=agent_config.get("allow_delegation", False)
        )
        
        agents[agent_config["id"]] = agent
    
    # Create tasks
    tasks = {}
    for task_config in config["tasks"]:
        # Get context tasks
        context_tasks = []
        for context_id in task_config.get("context", []):
            if context_id in tasks:
                context_tasks.append(tasks[context_id])
        
        # Format description
        description = task_config["description"].format(
            destination=destination,
            duration=duration,
            budget=budget
        )
        
        # Add format instruction to budget task
        if task_config["agent"] == "budget_agent":
            description += f"\n\n{format_instruction}"
        
        task = Task(
            description=description,
            expected_output=task_config["expected_output"],
            agent=agents[task_config["agent"]],
            context=context_tasks if context_tasks else None
        )
        
        tasks[task_config["id"]] = task
    
    # Order tasks based on workflow
    ordered_tasks = []
    for workflow_step in config.get("workflow", []):
        from_task = workflow_step["from"]
        to_task = workflow_step["to"]
        
        if from_task in tasks and from_task not in [t.description for t in ordered_tasks]:
            ordered_tasks.append(tasks[from_task])
        if to_task in tasks and to_task not in [t.description for t in ordered_tasks]:
            ordered_tasks.append(tasks[to_task])
    
    # Fallback to all tasks if no workflow defined
    if not ordered_tasks:
        ordered_tasks = list(tasks.values())
    
    return Crew(
        agents=list(agents.values()),
        tasks=ordered_tasks,
        verbose=True,
        process=Process.sequential
    )