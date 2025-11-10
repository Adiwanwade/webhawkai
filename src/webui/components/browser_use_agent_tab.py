# import asyncio
# import json
# import logging
# import os
# import uuid
# from typing import Any, AsyncGenerator, Dict, Optional

# import gradio as gr

# # from browser_use.agent.service import Agent
# from browser_use.agent.views import (
#     AgentHistoryList,
#     AgentOutput,
# )
# from browser_use.browser.browser import BrowserConfig
# from browser_use.browser.context import BrowserContext, BrowserContextConfig
# from browser_use.browser.views import BrowserState
# from gradio.components import Component
# from langchain_core.language_models.chat_models import BaseChatModel

# from src.agent.browser_use.browser_use_agent import BrowserUseAgent
# from src.browser.custom_browser import CustomBrowser
# from src.controller.custom_controller import CustomController
# from src.utils import llm_provider
# from src.webui.webui_manager import WebuiManager

# logger = logging.getLogger(__name__)


# # --- Helper Functions --- (Defined at module level)


# async def _initialize_llm(
#         provider: Optional[str],
#         model_name: Optional[str],
#         temperature: float,
#         base_url: Optional[str],
#         api_key: Optional[str],
#         num_ctx: Optional[int] = None,
# ) -> Optional[BaseChatModel]:
#     """Initializes the LLM based on settings. Returns None if provider/model is missing."""
#     if not provider or not model_name:
#         logger.info("LLM Provider or Model Name not specified, LLM will be None.")
#         return None
#     try:
#         # Use your actual LLM provider logic here
#         logger.info(
#             f"Initializing LLM: Provider={provider}, Model={model_name}, Temp={temperature}"
#         )
#         # Example using a placeholder function
#         llm = llm_provider.get_llm_model(
#             provider=provider,
#             model_name=model_name,
#             temperature=temperature,
#             base_url=base_url or None,
#             api_key=api_key or None,
#             # Add other relevant params like num_ctx for ollama
#             num_ctx=num_ctx if provider == "ollama" else None,
#         )
#         return llm
#     except Exception as e:
#         logger.error(f"Failed to initialize LLM: {e}", exc_info=True)
#         gr.Warning(
#             f"Failed to initialize LLM '{model_name}' for provider '{provider}'. Please check settings. Error: {e}"
#         )
#         return None


# def _get_config_value(
#         webui_manager: WebuiManager,
#         comp_dict: Dict[gr.components.Component, Any],
#         comp_id_suffix: str,
#         default: Any = None,
# ) -> Any:
#     """Safely get value from component dictionary using its ID suffix relative to the tab."""
#     # Assumes component ID format is "tab_name.comp_name"
#     tab_name = "browser_use_agent"  # Hardcode or derive if needed
#     comp_id = f"{tab_name}.{comp_id_suffix}"
#     # Need to find the component object first using the ID from the manager
#     try:
#         comp = webui_manager.get_component_by_id(comp_id)
#         return comp_dict.get(comp, default)
#     except KeyError:
#         # Try accessing settings tabs as well
#         for prefix in ["agent_settings", "browser_settings"]:
#             try:
#                 comp_id = f"{prefix}.{comp_id_suffix}"
#                 comp = webui_manager.get_component_by_id(comp_id)
#                 return comp_dict.get(comp, default)
#             except KeyError:
#                 continue
#         logger.warning(
#             f"Component with suffix '{comp_id_suffix}' not found in manager for value lookup."
#         )
#         return default


# def _format_agent_output(model_output: AgentOutput) -> str:
#     """Formats AgentOutput for display in the chatbot using JSON."""
#     content = ""
#     if model_output:
#         try:
#             # Directly use model_dump if actions and current_state are Pydantic models
#             action_dump = [
#                 action.model_dump(exclude_none=True) for action in model_output.action
#             ]

#             state_dump = model_output.current_state.model_dump(exclude_none=True)
#             model_output_dump = {
#                 "current_state": state_dump,
#                 "action": action_dump,
#             }
#             # Dump to JSON string with indentation
#             json_string = json.dumps(model_output_dump, indent=4, ensure_ascii=False)
#             # Wrap in <pre><code> for proper display in HTML
#             content = f"<pre><code class='language-json'>{json_string}</code></pre>"

#         except AttributeError as ae:
#             logger.error(
#                 f"AttributeError during model dump: {ae}. Check if 'action' or 'current_state' or their items support 'model_dump'."
#             )
#             content = f"<pre><code>Error: Could not format agent output (AttributeError: {ae}).\nRaw output: {str(model_output)}</code></pre>"
#         except Exception as e:
#             logger.error(f"Error formatting agent output: {e}", exc_info=True)
#             # Fallback to simple string representation on error
#             content = f"<pre><code>Error formatting agent output.\nRaw output:\n{str(model_output)}</code></pre>"

#     return content.strip()


# # --- Updated Callback Implementation ---


# async def _handle_new_step(
#         webui_manager: WebuiManager, state: BrowserState, output: AgentOutput, step_num: int
# ):
#     """Callback for each step taken by the agent, including screenshot display."""

#     # Use the correct chat history attribute name from the user's code
#     if not hasattr(webui_manager, "bu_chat_history"):
#         logger.error(
#             "Attribute 'bu_chat_history' not found in webui_manager! Cannot add chat message."
#         )
#         # Initialize it maybe? Or raise an error? For now, log and potentially skip chat update.
#         webui_manager.bu_chat_history = []  # Initialize if missing (consider if this is the right place)
#         # return # Or stop if this is critical
#     step_num -= 1
#     logger.info(f"Step {step_num} completed.")

#     # --- Screenshot Handling ---
#     screenshot_html = ""
#     # Ensure state.screenshot exists and is not empty before proceeding
#     # Use getattr for safer access
#     screenshot_data = getattr(state, "screenshot", None)
#     if screenshot_data:
#         try:
#             # Basic validation: check if it looks like base64
#             if (
#                     isinstance(screenshot_data, str) and len(screenshot_data) > 100
#             ):  # Arbitrary length check
#                 # *** UPDATED STYLE: Removed centering, adjusted width ***
#                 img_tag = f'<img src="data:image/jpeg;base64,{screenshot_data}" alt="Step {step_num} Screenshot" style="max-width: 800px; max-height: 600px; object-fit:contain;" />'
#                 screenshot_html = (
#                         img_tag + "<br/>"
#                 )  # Use <br/> for line break after inline-block image
#             else:
#                 logger.warning(
#                     f"Screenshot for step {step_num} seems invalid (type: {type(screenshot_data)}, len: {len(screenshot_data) if isinstance(screenshot_data, str) else 'N/A'})."
#                 )
#                 screenshot_html = "**[Invalid screenshot data]**<br/>"

#         except Exception as e:
#             logger.error(
#                 f"Error processing or formatting screenshot for step {step_num}: {e}",
#                 exc_info=True,
#             )
#             screenshot_html = "**[Error displaying screenshot]**<br/>"
#     else:
#         logger.debug(f"No screenshot available for step {step_num}.")

#     # --- Format Agent Output ---
#     formatted_output = _format_agent_output(output)  # Use the updated function

#     # --- Combine and Append to Chat ---
#     step_header = f"--- **Step {step_num}** ---"
#     # Combine header, image (with line break), and JSON block
#     final_content = step_header + "<br/>" + screenshot_html + formatted_output

#     chat_message = {
#         "role": "assistant",
#         "content": final_content.strip(),  # Remove leading/trailing whitespace
#     }

#     # Append to the correct chat history list
#     webui_manager.bu_chat_history.append(chat_message)

#     await asyncio.sleep(0.05)


# def _handle_done(webui_manager: WebuiManager, history: AgentHistoryList):
#     """Callback when the agent finishes the task (success or failure)."""
#     logger.info(
#         f"Agent task finished. Duration: {history.total_duration_seconds():.2f}s, Tokens: {history.total_input_tokens()}"
#     )
#     final_summary = "**Task Completed**\n"
#     final_summary += f"- Duration: {history.total_duration_seconds():.2f} seconds\n"
#     final_summary += f"- Total Input Tokens: {history.total_input_tokens()}\n"  # Or total tokens if available

#     final_result = history.final_result()
#     if final_result:
#         final_summary += f"- Final Result: {final_result}\n"

#     errors = history.errors()
#     if errors and any(errors):
#         final_summary += f"- **Errors:**\n```\n{errors}\n```\n"
#     else:
#         final_summary += "- Status: Success\n"

#     webui_manager.bu_chat_history.append(
#         {"role": "assistant", "content": final_summary}
#     )


# async def _ask_assistant_callback(
#         webui_manager: WebuiManager, query: str, browser_context: BrowserContext
# ) -> Dict[str, Any]:
#     """Callback triggered by the agent's ask_for_assistant action."""
#     logger.info("Agent requires assistance. Waiting for user input.")

#     if not hasattr(webui_manager, "_chat_history"):
#         logger.error("Chat history not found in webui_manager during ask_assistant!")
#         return {"response": "Internal Error: Cannot display help request."}

#     webui_manager.bu_chat_history.append(
#         {
#             "role": "assistant",
#             "content": f"**Need Help:** {query}\nPlease provide information or perform the required action in the browser, then type your response/confirmation below and click 'Submit Response'.",
#         }
#     )

#     # Use state stored in webui_manager
#     webui_manager.bu_response_event = asyncio.Event()
#     webui_manager.bu_user_help_response = None  # Reset previous response

#     try:
#         logger.info("Waiting for user response event...")
#         await asyncio.wait_for(
#             webui_manager.bu_response_event.wait(), timeout=3600.0
#         )  # Long timeout
#         logger.info("User response event received.")
#     except asyncio.TimeoutError:
#         logger.warning("Timeout waiting for user assistance.")
#         webui_manager.bu_chat_history.append(
#             {
#                 "role": "assistant",
#                 "content": "**Timeout:** No response received. Trying to proceed.",
#             }
#         )
#         webui_manager.bu_response_event = None  # Clear the event
#         return {"response": "Timeout: User did not respond."}  # Inform the agent

#     response = webui_manager.bu_user_help_response
#     webui_manager.bu_chat_history.append(
#         {"role": "user", "content": response}
#     )  # Show user response in chat
#     webui_manager.bu_response_event = (
#         None  # Clear the event for the next potential request
#     )
#     return {"response": response}


# # --- Core Agent Execution Logic --- (Needs access to webui_manager)


# async def run_agent_task(
#         webui_manager: WebuiManager, components: Dict[gr.components.Component, Any]
# ) -> AsyncGenerator[Dict[gr.components.Component, Any], None]:
#     """Handles the entire lifecycle of initializing and running the agent."""

#     # --- Get Components ---
#     # Need handles to specific UI components to update them
#     user_input_comp = webui_manager.get_component_by_id("browser_use_agent.user_input")
#     run_button_comp = webui_manager.get_component_by_id("browser_use_agent.run_button")
#     stop_button_comp = webui_manager.get_component_by_id(
#         "browser_use_agent.stop_button"
#     )
#     pause_resume_button_comp = webui_manager.get_component_by_id(
#         "browser_use_agent.pause_resume_button"
#     )
#     clear_button_comp = webui_manager.get_component_by_id(
#         "browser_use_agent.clear_button"
#     )
#     chatbot_comp = webui_manager.get_component_by_id("browser_use_agent.chatbot")
#     history_file_comp = webui_manager.get_component_by_id(
#         "browser_use_agent.agent_history_file"
#     )
#     gif_comp = webui_manager.get_component_by_id("browser_use_agent.recording_gif")
#     browser_view_comp = webui_manager.get_component_by_id(
#         "browser_use_agent.browser_view"
#     )

#     # --- 1. Get Task and Initial UI Update ---
#     task = components.get(user_input_comp, "").strip()
#     if not task:
#         gr.Warning("Please enter a task.")
#         yield {run_button_comp: gr.update(interactive=True)}
#         return

#     # Set running state indirectly via _current_task
#     webui_manager.bu_chat_history.append({"role": "user", "content": task})

#     yield {
#         user_input_comp: gr.Textbox(
#             value="", interactive=False, placeholder="Agent is running..."
#         ),
#         run_button_comp: gr.Button(value="⏳ Running...", interactive=False),
#         stop_button_comp: gr.Button(interactive=True),
#         pause_resume_button_comp: gr.Button(value="⏸️ Pause", interactive=True),
#         clear_button_comp: gr.Button(interactive=False),
#         chatbot_comp: gr.update(value=webui_manager.bu_chat_history),
#         history_file_comp: gr.update(value=None),
#         gif_comp: gr.update(value=None),
#     }

#     # --- Agent Settings ---
#     # Access settings values via components dict, getting IDs from webui_manager
#     def get_setting(key, default=None):
#         comp = webui_manager.id_to_component.get(f"agent_settings.{key}")
#         return components.get(comp, default) if comp else default

#     override_system_prompt = get_setting("override_system_prompt") or None
#     extend_system_prompt = get_setting("extend_system_prompt") or None
#     llm_provider_name = get_setting(
#         "llm_provider", None
#     )  # Default to None if not found
#     llm_model_name = get_setting("llm_model_name", None)
#     llm_temperature = get_setting("llm_temperature", 0.6)
#     use_vision = get_setting("use_vision", True)
#     ollama_num_ctx = get_setting("ollama_num_ctx", 16000)
#     llm_base_url = get_setting("llm_base_url") or None
#     llm_api_key = get_setting("llm_api_key") or None
#     max_steps = get_setting("max_steps", 100)
#     max_actions = get_setting("max_actions", 10)
#     max_input_tokens = get_setting("max_input_tokens", 128000)
#     tool_calling_str = get_setting("tool_calling_method", "auto")
#     tool_calling_method = tool_calling_str if tool_calling_str != "None" else None
#     mcp_server_config_comp = webui_manager.id_to_component.get(
#         "agent_settings.mcp_server_config"
#     )
#     mcp_server_config_str = (
#         components.get(mcp_server_config_comp) if mcp_server_config_comp else None
#     )
#     mcp_server_config = (
#         json.loads(mcp_server_config_str) if mcp_server_config_str else None
#     )

#     # Planner LLM Settings (Optional)
#     planner_llm_provider_name = get_setting("planner_llm_provider") or None
#     planner_llm = None
#     planner_use_vision = False
#     if planner_llm_provider_name:
#         planner_llm_model_name = get_setting("planner_llm_model_name")
#         planner_llm_temperature = get_setting("planner_llm_temperature", 0.6)
#         planner_ollama_num_ctx = get_setting("planner_ollama_num_ctx", 16000)
#         planner_llm_base_url = get_setting("planner_llm_base_url") or None
#         planner_llm_api_key = get_setting("planner_llm_api_key") or None
#         planner_use_vision = get_setting("planner_use_vision", False)

#         planner_llm = await _initialize_llm(
#             planner_llm_provider_name,
#             planner_llm_model_name,
#             planner_llm_temperature,
#             planner_llm_base_url,
#             planner_llm_api_key,
#             planner_ollama_num_ctx if planner_llm_provider_name == "ollama" else None,
#         )

#     # --- Browser Settings ---
#     def get_browser_setting(key, default=None):
#         comp = webui_manager.id_to_component.get(f"browser_settings.{key}")
#         return components.get(comp, default) if comp else default

#     browser_binary_path = get_browser_setting("browser_binary_path") or None
#     browser_user_data_dir = get_browser_setting("browser_user_data_dir") or None
#     use_own_browser = get_browser_setting(
#         "use_own_browser", False
#     )  # Logic handled by CDP/WSS presence
#     keep_browser_open = get_browser_setting("keep_browser_open", False)
#     headless = get_browser_setting("headless", False)
#     disable_security = get_browser_setting("disable_security", False)
#     window_w = int(get_browser_setting("window_w", 1280))
#     window_h = int(get_browser_setting("window_h", 1100))
#     cdp_url = get_browser_setting("cdp_url") or None
#     wss_url = get_browser_setting("wss_url") or None
#     save_recording_path = get_browser_setting("save_recording_path") or None
#     save_trace_path = get_browser_setting("save_trace_path") or None
#     save_agent_history_path = get_browser_setting(
#         "save_agent_history_path", "./tmp/agent_history"
#     )
#     save_download_path = get_browser_setting("save_download_path", "./tmp/downloads")

#     stream_vw = 70
#     stream_vh = int(70 * window_h // window_w)

#     os.makedirs(save_agent_history_path, exist_ok=True)
#     if save_recording_path:
#         os.makedirs(save_recording_path, exist_ok=True)
#     if save_trace_path:
#         os.makedirs(save_trace_path, exist_ok=True)
#     if save_download_path:
#         os.makedirs(save_download_path, exist_ok=True)

#     # --- 2. Initialize LLM ---
#     main_llm = await _initialize_llm(
#         llm_provider_name,
#         llm_model_name,
#         llm_temperature,
#         llm_base_url,
#         llm_api_key,
#         ollama_num_ctx if llm_provider_name == "ollama" else None,
#     )

#     # Pass the webui_manager instance to the callback when wrapping it
#     async def ask_callback_wrapper(
#             query: str, browser_context: BrowserContext
#     ) -> Dict[str, Any]:
#         return await _ask_assistant_callback(webui_manager, query, browser_context)

#     if not webui_manager.bu_controller:
#         webui_manager.bu_controller = CustomController(
#             ask_assistant_callback=ask_callback_wrapper
#         )
#         await webui_manager.bu_controller.setup_mcp_client(mcp_server_config)

#     # --- 4. Initialize Browser and Context ---
#     should_close_browser_on_finish = not keep_browser_open

#     try:
#         # Close existing resources if not keeping open
#         if not keep_browser_open:
#             if webui_manager.bu_browser_context:
#                 logger.info("Closing previous browser context.")
#                 await webui_manager.bu_browser_context.close()
#                 webui_manager.bu_browser_context = None
#             if webui_manager.bu_browser:
#                 logger.info("Closing previous browser.")
#                 await webui_manager.bu_browser.close()
#                 webui_manager.bu_browser = None

#         # Create Browser if needed
#         if not webui_manager.bu_browser:
#             logger.info("Launching new browser instance.")
#             extra_args = []
#             if use_own_browser:
#                 browser_binary_path = os.getenv("BROWSER_PATH", None) or browser_binary_path
#                 if browser_binary_path == "":
#                     browser_binary_path = None
#                 browser_user_data = browser_user_data_dir or os.getenv("BROWSER_USER_DATA", None)
#                 if browser_user_data:
#                     extra_args += [f"--user-data-dir={browser_user_data}"]
#             else:
#                 browser_binary_path = None

#             webui_manager.bu_browser = CustomBrowser(
#                 config=BrowserConfig(
#                     headless=headless,
#                     disable_security=disable_security,
#                     browser_binary_path=browser_binary_path,
#                     extra_browser_args=extra_args,
#                     wss_url=wss_url,
#                     cdp_url=cdp_url,
#                     new_context_config=BrowserContextConfig(
#                         window_width=window_w,
#                         window_height=window_h,
#                     )
#                 )
#             )

#         # Create Context if needed
#         if not webui_manager.bu_browser_context:
#             logger.info("Creating new browser context.")
#             context_config = BrowserContextConfig(
#                 trace_path=save_trace_path if save_trace_path else None,
#                 save_recording_path=save_recording_path
#                 if save_recording_path
#                 else None,
#                 save_downloads_path=save_download_path if save_download_path else None,
#                 window_height=window_h,
#                 window_width=window_w,
#             )
#             if not webui_manager.bu_browser:
#                 raise ValueError("Browser not initialized, cannot create context.")
#             webui_manager.bu_browser_context = (
#                 await webui_manager.bu_browser.new_context(config=context_config)
#             )

#         # --- 5. Initialize or Update Agent ---
#         webui_manager.bu_agent_task_id = str(uuid.uuid4())  # New ID for this task run
#         os.makedirs(
#             os.path.join(save_agent_history_path, webui_manager.bu_agent_task_id),
#             exist_ok=True,
#         )
#         history_file = os.path.join(
#             save_agent_history_path,
#             webui_manager.bu_agent_task_id,
#             f"{webui_manager.bu_agent_task_id}.json",
#         )
#         gif_path = os.path.join(
#             save_agent_history_path,
#             webui_manager.bu_agent_task_id,
#             f"{webui_manager.bu_agent_task_id}.gif",
#         )

#         # Pass the webui_manager to callbacks when wrapping them
#         async def step_callback_wrapper(
#                 state: BrowserState, output: AgentOutput, step_num: int
#         ):
#             await _handle_new_step(webui_manager, state, output, step_num)

#         def done_callback_wrapper(history: AgentHistoryList):
#             _handle_done(webui_manager, history)

#         if not webui_manager.bu_agent:
#             logger.info(f"Initializing new agent for task: {task}")
#             if not webui_manager.bu_browser or not webui_manager.bu_browser_context:
#                 raise ValueError(
#                     "Browser or Context not initialized, cannot create agent."
#                 )
#             webui_manager.bu_agent = BrowserUseAgent(
#                 task=task,
#                 llm=main_llm,
#                 browser=webui_manager.bu_browser,
#                 browser_context=webui_manager.bu_browser_context,
#                 controller=webui_manager.bu_controller,
#                 register_new_step_callback=step_callback_wrapper,
#                 register_done_callback=done_callback_wrapper,
#                 use_vision=use_vision,
#                 override_system_message=override_system_prompt,
#                 extend_system_message=extend_system_prompt,
#                 max_input_tokens=max_input_tokens,
#                 max_actions_per_step=max_actions,
#                 tool_calling_method=tool_calling_method,
#                 planner_llm=planner_llm,
#                 use_vision_for_planner=planner_use_vision if planner_llm else False,
#                 source="webui",
#             )
#             webui_manager.bu_agent.state.agent_id = webui_manager.bu_agent_task_id
#             webui_manager.bu_agent.settings.generate_gif = gif_path
#         else:
#             webui_manager.bu_agent.state.agent_id = webui_manager.bu_agent_task_id
#             webui_manager.bu_agent.add_new_task(task)
#             webui_manager.bu_agent.settings.generate_gif = gif_path
#             webui_manager.bu_agent.browser = webui_manager.bu_browser
#             webui_manager.bu_agent.browser_context = webui_manager.bu_browser_context
#             webui_manager.bu_agent.controller = webui_manager.bu_controller

#         # --- 6. Run Agent Task and Stream Updates ---
#         agent_run_coro = webui_manager.bu_agent.run(max_steps=max_steps)
#         agent_task = asyncio.create_task(agent_run_coro)
#         webui_manager.bu_current_task = agent_task  # Store the task

#         last_chat_len = len(webui_manager.bu_chat_history)
#         while not agent_task.done():
#             is_paused = webui_manager.bu_agent.state.paused
#             is_stopped = webui_manager.bu_agent.state.stopped

#             # Check for pause state
#             if is_paused:
#                 yield {
#                     pause_resume_button_comp: gr.update(
#                         value="▶️ Resume", interactive=True
#                     ),
#                     stop_button_comp: gr.update(interactive=True),
#                 }
#                 # Wait until pause is released or task is stopped/done
#                 while is_paused and not agent_task.done():
#                     # Re-check agent state in loop
#                     is_paused = webui_manager.bu_agent.state.paused
#                     is_stopped = webui_manager.bu_agent.state.stopped
#                     if is_stopped:  # Stop signal received while paused
#                         break
#                     await asyncio.sleep(0.2)

#                 if (
#                         agent_task.done() or is_stopped
#                 ):  # If stopped or task finished while paused
#                     break

#                 # If resumed, yield UI update
#                 yield {
#                     pause_resume_button_comp: gr.update(
#                         value="⏸️ Pause", interactive=True
#                     ),
#                     run_button_comp: gr.update(
#                         value="⏳ Running...", interactive=False
#                     ),
#                 }

#             # Check if agent stopped itself or stop button was pressed (which sets agent.state.stopped)
#             if is_stopped:
#                 logger.info("Agent has stopped (internally or via stop button).")
#                 if not agent_task.done():
#                     # Ensure the task coroutine finishes if agent just set flag
#                     try:
#                         await asyncio.wait_for(
#                             agent_task, timeout=1.0
#                         )  # Give it a moment to exit run()
#                     except asyncio.TimeoutError:
#                         logger.warning(
#                             "Agent task did not finish quickly after stop signal, cancelling."
#                         )
#                         agent_task.cancel()
#                     except Exception:  # Catch task exceptions if it errors on stop
#                         pass
#                 break  # Exit the streaming loop

#             # Check if agent is asking for help (via response_event)
#             update_dict = {}
#             if webui_manager.bu_response_event is not None:
#                 update_dict = {
#                     user_input_comp: gr.update(
#                         placeholder="Agent needs help. Enter response and submit.",
#                         interactive=True,
#                     ),
#                     run_button_comp: gr.update(
#                         value="✔️ Submit Response", interactive=True
#                     ),
#                     pause_resume_button_comp: gr.update(interactive=False),
#                     stop_button_comp: gr.update(interactive=False),
#                     chatbot_comp: gr.update(value=webui_manager.bu_chat_history),
#                 }
#                 last_chat_len = len(webui_manager.bu_chat_history)
#                 yield update_dict
#                 # Wait until response is submitted or task finishes
#                 await webui_manager.bu_response_event.wait()

#                 # Restore UI after response submitted or if task ended unexpectedly
#                 if not agent_task.done():
#                     yield {
#                         user_input_comp: gr.update(
#                             placeholder="Agent is running...", interactive=False
#                         ),
#                         run_button_comp: gr.update(
#                             value="⏳ Running...", interactive=False
#                         ),
#                         pause_resume_button_comp: gr.update(interactive=True),
#                         stop_button_comp: gr.update(interactive=True),
#                     }
#                 else:
#                     break  # Task finished while waiting for response

#             # Update Chatbot if new messages arrived via callbacks
#             if len(webui_manager.bu_chat_history) > last_chat_len:
#                 update_dict[chatbot_comp] = gr.update(
#                     value=webui_manager.bu_chat_history
#                 )
#                 last_chat_len = len(webui_manager.bu_chat_history)

#             # Update Browser View
#             if headless and webui_manager.bu_browser_context:
#                 try:
#                     screenshot_b64 = (
#                         await webui_manager.bu_browser_context.take_screenshot()
#                     )
#                     if screenshot_b64:
#                         html_content = f'<img src="data:image/jpeg;base64,{screenshot_b64}" style="width:{stream_vw}vw; height:{stream_vh}vh ; border:1px solid #ccc;">'
#                         update_dict[browser_view_comp] = gr.update(
#                             value=html_content, visible=True
#                         )
#                     else:
#                         html_content = f"<h1 style='width:{stream_vw}vw; height:{stream_vh}vh'>Waiting for browser session...</h1>"
#                         update_dict[browser_view_comp] = gr.update(
#                             value=html_content, visible=True
#                         )
#                 except Exception as e:
#                     logger.debug(f"Failed to capture screenshot: {e}")
#                     update_dict[browser_view_comp] = gr.update(
#                         value="<div style='...'>Error loading view...</div>",
#                         visible=True,
#                     )
#             else:
#                 update_dict[browser_view_comp] = gr.update(visible=False)

#             # Yield accumulated updates
#             if update_dict:
#                 yield update_dict

#             await asyncio.sleep(0.1)  # Polling interval

#         # --- 7. Task Finalization ---
#         webui_manager.bu_agent.state.paused = False
#         webui_manager.bu_agent.state.stopped = False
#         final_update = {}
#         try:
#             logger.info("Agent task completing...")
#             # Await the task ensure completion and catch exceptions if not already caught
#             if not agent_task.done():
#                 await agent_task  # Retrieve result/exception
#             elif agent_task.exception():  # Check if task finished with exception
#                 agent_task.result()  # Raise the exception to be caught below
#             logger.info("Agent task completed processing.")

#             logger.info(f"Explicitly saving agent history to: {history_file}")
#             webui_manager.bu_agent.save_history(history_file)

#             if os.path.exists(history_file):
#                 final_update[history_file_comp] = gr.File(value=history_file)

#             if gif_path and os.path.exists(gif_path):
#                 logger.info(f"GIF found at: {gif_path}")
#                 final_update[gif_comp] = gr.Image(value=gif_path)

#         except asyncio.CancelledError:
#             logger.info("Agent task was cancelled.")
#             if not any(
#                     "Cancelled" in msg.get("content", "")
#                     for msg in webui_manager.bu_chat_history
#                     if msg.get("role") == "assistant"
#             ):
#                 webui_manager.bu_chat_history.append(
#                     {"role": "assistant", "content": "**Task Cancelled**."}
#                 )
#             final_update[chatbot_comp] = gr.update(value=webui_manager.bu_chat_history)
#         except Exception as e:
#             logger.error(f"Error during agent execution: {e}", exc_info=True)
#             error_message = (
#                 f"**Agent Execution Error:**\n```\n{type(e).__name__}: {e}\n```"
#             )
#             if not any(
#                     error_message in msg.get("content", "")
#                     for msg in webui_manager.bu_chat_history
#                     if msg.get("role") == "assistant"
#             ):
#                 webui_manager.bu_chat_history.append(
#                     {"role": "assistant", "content": error_message}
#                 )
#             final_update[chatbot_comp] = gr.update(value=webui_manager.bu_chat_history)
#             gr.Error(f"Agent execution failed: {e}")

#         finally:
#             webui_manager.bu_current_task = None  # Clear the task reference

#             # Close browser/context if requested
#             if should_close_browser_on_finish:
#                 if webui_manager.bu_browser_context:
#                     logger.info("Closing browser context after task.")
#                     await webui_manager.bu_browser_context.close()
#                     webui_manager.bu_browser_context = None
#                 if webui_manager.bu_browser:
#                     logger.info("Closing browser after task.")
#                     await webui_manager.bu_browser.close()
#                     webui_manager.bu_browser = None

#             # --- 8. Final UI Update ---
#             final_update.update(
#                 {
#                     user_input_comp: gr.update(
#                         value="",
#                         interactive=True,
#                         placeholder="Enter your next task...",
#                     ),
#                     run_button_comp: gr.update(value="▶️ Submit Task", interactive=True),
#                     stop_button_comp: gr.update(value="⏹️ Stop", interactive=False),
#                     pause_resume_button_comp: gr.update(
#                         value="⏸️ Pause", interactive=False
#                     ),
#                     clear_button_comp: gr.update(interactive=True),
#                     # Ensure final chat history is shown
#                     chatbot_comp: gr.update(value=webui_manager.bu_chat_history),
#                 }
#             )
#             yield final_update

#     except Exception as e:
#         # Catch errors during setup (before agent run starts)
#         logger.error(f"Error setting up agent task: {e}", exc_info=True)
#         webui_manager.bu_current_task = None  # Ensure state is reset
#         yield {
#             user_input_comp: gr.update(
#                 interactive=True, placeholder="Error during setup. Enter task..."
#             ),
#             run_button_comp: gr.update(value="▶️ Submit Task", interactive=True),
#             stop_button_comp: gr.update(value="⏹️ Stop", interactive=False),
#             pause_resume_button_comp: gr.update(value="⏸️ Pause", interactive=False),
#             clear_button_comp: gr.update(interactive=True),
#             chatbot_comp: gr.update(
#                 value=webui_manager.bu_chat_history
#                       + [{"role": "assistant", "content": f"**Setup Error:** {e}"}]
#             ),
#         }


# # --- Button Click Handlers --- (Need access to webui_manager)


# async def handle_submit(
#         webui_manager: WebuiManager, components: Dict[gr.components.Component, Any]
# ):
#     """Handles clicks on the main 'Submit' button."""
#     user_input_comp = webui_manager.get_component_by_id("browser_use_agent.user_input")
#     user_input_value = components.get(user_input_comp, "").strip()

#     # Check if waiting for user assistance
#     if webui_manager.bu_response_event and not webui_manager.bu_response_event.is_set():
#         logger.info(f"User submitted assistance: {user_input_value}")
#         webui_manager.bu_user_help_response = (
#             user_input_value if user_input_value else "User provided no text response."
#         )
#         webui_manager.bu_response_event.set()
#         # UI updates handled by the main loop reacting to the event being set
#         yield {
#             user_input_comp: gr.update(
#                 value="",
#                 interactive=False,
#                 placeholder="Waiting for agent to continue...",
#             ),
#             webui_manager.get_component_by_id(
#                 "browser_use_agent.run_button"
#             ): gr.update(value="⏳ Running...", interactive=False),
#         }
#     # Check if a task is currently running (using _current_task)
#     elif webui_manager.bu_current_task and not webui_manager.bu_current_task.done():
#         logger.warning(
#             "Submit button clicked while agent is already running and not asking for help."
#         )
#         gr.Info("Agent is currently running. Please wait or use Stop/Pause.")
#         yield {}  # No change
#     else:
#         # Handle submission for a new task
#         logger.info("Submit button clicked for new task.")
#         # Use async generator to stream updates from run_agent_task
#         async for update in run_agent_task(webui_manager, components):
#             yield update


# async def handle_stop(webui_manager: WebuiManager):
#     """Handles clicks on the 'Stop' button."""
#     logger.info("Stop button clicked.")
#     agent = webui_manager.bu_agent
#     task = webui_manager.bu_current_task

#     if agent and task and not task.done():
#         # Signal the agent to stop by setting its internal flag
#         agent.state.stopped = True
#         agent.state.paused = False  # Ensure not paused if stopped
#         return {
#             webui_manager.get_component_by_id(
#                 "browser_use_agent.stop_button"
#             ): gr.update(interactive=False, value="⏹️ Stopping..."),
#             webui_manager.get_component_by_id(
#                 "browser_use_agent.pause_resume_button"
#             ): gr.update(interactive=False),
#             webui_manager.get_component_by_id(
#                 "browser_use_agent.run_button"
#             ): gr.update(interactive=False),
#         }
#     else:
#         logger.warning("Stop clicked but agent is not running or task is already done.")
#         # Reset UI just in case it's stuck
#         return {
#             webui_manager.get_component_by_id(
#                 "browser_use_agent.run_button"
#             ): gr.update(interactive=True),
#             webui_manager.get_component_by_id(
#                 "browser_use_agent.stop_button"
#             ): gr.update(interactive=False),
#             webui_manager.get_component_by_id(
#                 "browser_use_agent.pause_resume_button"
#             ): gr.update(interactive=False),
#             webui_manager.get_component_by_id(
#                 "browser_use_agent.clear_button"
#             ): gr.update(interactive=True),
#         }


# async def handle_pause_resume(webui_manager: WebuiManager):
#     """Handles clicks on the 'Pause/Resume' button."""
#     agent = webui_manager.bu_agent
#     task = webui_manager.bu_current_task

#     if agent and task and not task.done():
#         if agent.state.paused:
#             logger.info("Resume button clicked.")
#             agent.resume()
#             # UI update happens in main loop
#             return {
#                 webui_manager.get_component_by_id(
#                     "browser_use_agent.pause_resume_button"
#                 ): gr.update(value="⏸️ Pause", interactive=True)
#             }  # Optimistic update
#         else:
#             logger.info("Pause button clicked.")
#             agent.pause()
#             return {
#                 webui_manager.get_component_by_id(
#                     "browser_use_agent.pause_resume_button"
#                 ): gr.update(value="▶️ Resume", interactive=True)
#             }  # Optimistic update
#     else:
#         logger.warning(
#             "Pause/Resume clicked but agent is not running or doesn't support state."
#         )
#         return {}  # No change


# async def handle_clear(webui_manager: WebuiManager):
#     """Handles clicks on the 'Clear' button."""
#     logger.info("Clear button clicked.")

#     # Stop any running task first
#     task = webui_manager.bu_current_task
#     if task and not task.done():
#         logger.info("Clearing requires stopping the current task.")
#         webui_manager.bu_agent.stop()
#         task.cancel()
#         try:
#             await asyncio.wait_for(task, timeout=2.0)  # Wait briefly
#         except (asyncio.CancelledError, asyncio.TimeoutError):
#             pass
#         except Exception as e:
#             logger.warning(f"Error stopping task on clear: {e}")
#     webui_manager.bu_current_task = None

#     if webui_manager.bu_controller:
#         await webui_manager.bu_controller.close_mcp_client()
#         webui_manager.bu_controller = None
#     webui_manager.bu_agent = None

#     # Reset state stored in manager
#     webui_manager.bu_chat_history = []
#     webui_manager.bu_response_event = None
#     webui_manager.bu_user_help_response = None
#     webui_manager.bu_agent_task_id = None

#     logger.info("Agent state and browser resources cleared.")

#     # Reset UI components
#     return {
#         webui_manager.get_component_by_id("browser_use_agent.chatbot"): gr.update(
#             value=[]
#         ),
#         webui_manager.get_component_by_id("browser_use_agent.user_input"): gr.update(
#             value="", placeholder="Enter your task here..."
#         ),
#         webui_manager.get_component_by_id(
#             "browser_use_agent.agent_history_file"
#         ): gr.update(value=None),
#         webui_manager.get_component_by_id("browser_use_agent.recording_gif"): gr.update(
#             value=None
#         ),
#         webui_manager.get_component_by_id("browser_use_agent.browser_view"): gr.update(
#             value="<div style='...'>Browser Cleared</div>"
#         ),
#         webui_manager.get_component_by_id("browser_use_agent.run_button"): gr.update(
#             value="▶️ Submit Task", interactive=True
#         ),
#         webui_manager.get_component_by_id("browser_use_agent.stop_button"): gr.update(
#             interactive=False
#         ),
#         webui_manager.get_component_by_id(
#             "browser_use_agent.pause_resume_button"
#         ): gr.update(value="⏸️ Pause", interactive=False),
#         webui_manager.get_component_by_id("browser_use_agent.clear_button"): gr.update(
#             interactive=True
#         ),
#     }


# # --- Tab Creation Function ---


# def create_browser_use_agent_tab(webui_manager: WebuiManager):
#     """
#     Create the run agent tab, defining UI, state, and handlers.
#     Modernized UI + dedicated Pentest Mode that forces the agent to act as a professional
#     penetration tester against a single provided URL.
#     """
#     import re

#     webui_manager.init_browser_use_agent()

#     # --- Define UI Components ---
#     tab_components = {}
#     with gr.Row(equal_height=False):
#         # Left column: controls
#         with gr.Column(scale=3):
#             gr.Markdown("## 🔒 Professional Pentester Console")
#             gr.Markdown(
#                 "> Provide a target URL and choose a pentest profile. When **Pentest Mode** is ON\n"
#                 "the agent will only perform actions scoped to the target URL."
#             )

#             # Target URL
#             url_input = gr.Textbox(
#                 label="Target URL",
#                 placeholder="https://example.com",
#                 interactive=True,
#                 lines=1,
#                 elem_id="pentest_url",
#             )

#             # Pentest Mode toggle
#             pentest_mode = gr.Checkbox(
#                 label="Enable Pentest Mode (only accepts a URL)",
#                 value=True,
#                 interactive=True,
#                 elem_id="pentest_mode",
#             )

#             # Profiles
#             profile = gr.Dropdown(
#                 label="Pentest Profile",
#                 choices=["recon", "vuln-scan", "exploit", "full"],
#                 value="full",
#                 interactive=True,
#             )

#             # Modules selection
#             modules = gr.CheckboxGroup(
#                 label="Modules",
#                 choices=[
#                     "subdomain-enum",
#                     "directory-bruteforce",
#                     "port-scan",
#                     "cms-detection",
#                     "vuln-scan",
#                     "password-attack"
#                 ],
#                 value=["subdomain-enum", "vuln-scan"],
#                 interactive=True,
#             )

#             # Severity / depth slider
#             depth = gr.Slider(label="Depth / Intrusiveness (0: passive — 10: aggressive)", minimum=0, maximum=10, step=1, value=5)

#             # Professional system prompt override (optional)
#             pentester_prompt_override = gr.Textbox(
#                 label="(Optional) System prompt override for pentester persona",
#                 placeholder="You are a professional penetration tester. Be concise and provide evidence, PoCs, and remediation.",
#                 lines=2,
#                 interactive=True,
#             )

#             # Actions row
#             with gr.Row():
#                 run_button = gr.Button("▶️ Start Pentest", variant="primary", scale=2)
#                 stop_button = gr.Button("⏹️ Stop", interactive=False, variant="stop", scale=2)
#                 pause_resume_button = gr.Button("⏸️ Pause", interactive=False, variant="secondary", scale=2)
#                 clear_button = gr.Button("🗑️ Clear", interactive=True, variant="secondary", scale=2)

#             gr.Markdown("---")
#             gr.Markdown("### Output Options")
#             agent_history_file = gr.File(label="Agent History JSON", interactive=False)
#             recording_gif = gr.Image(label="Task Recording GIF", format="gif", interactive=False, type="filepath")

#         # Right column: chat + browser view
#         with gr.Column(scale=7):
#             chatbot = gr.Chatbot(
#                 lambda: webui_manager.bu_chat_history,
#                 elem_id="browser_use_chatbot",
#                 label="Agent Interaction / Findings",
#                 type="messages",
#                 height=600,
#                 show_copy_button=True,
#             )
#             browser_view = gr.HTML(
#                 value="<div style='width:100%; height:50vh; display:flex; justify-content:center; align-items:center; border-radius:8px; border:1px solid #e6e6e6; background-color:#fafafa;'><p>Browser Live View (headless screenshots)</p></div>",
#                 label="Browser Live View",
#                 elem_id="browser_view",
#                 visible=False,
#             )
#     # Hidden internal textbox for the agent's constructed task
#     try:
#         hidden_user_input = webui_manager.get_component_by_id("browser_use_agent.user_input")
#     except KeyError:
#         hidden_user_input = gr.Textbox(visible=False, value="", interactive=False, label="hidden_user_input")
#         webui_manager.add_components("browser_use_agent", {"user_input": hidden_user_input})
    
#     user_input = hidden_user_input

#     # --- Store components in manager with clear keys ---
#     tab_components.update(
#         dict(
#             chatbot=chatbot,
#             user_input=user_input,  # keep the original user_input mapped for compatibility
#             url_input=url_input,
#             pentest_mode=pentest_mode,
#             profile=profile,
#             modules=modules,
#             depth=depth,
#             pentester_prompt_override=pentester_prompt_override,
#             clear_button=clear_button,
#             run_button=run_button,
#             stop_button=stop_button,
#             pause_resume_button=pause_resume_button,
#             agent_history_file=agent_history_file,
#             recording_gif=recording_gif,
#             browser_view=browser_view,
#         )
#     )
#     webui_manager.add_components("browser_use_agent", tab_components)

#     all_managed_components = set(webui_manager.get_components())
#     run_tab_outputs = list(tab_components.values())

#     url_re = re.compile(
#         r"^(?:http|https)://"
#         r"(?:[a-zA-Z0-9\-._~%!$&'()*+,;=]+@)?"
#         r"(?:\[[0-9a-fA-F:]+\]|[a-zA-Z0-9\-._~%]+)"
#         r"(?::\d+)?(?:/.*)?$"
#     )

#     async def submit_wrapper(components_dict: Dict[Component, Any]):
#         """
#         Pre-process inputs when Pentest Mode is enabled:
#         - Validate URL
#         - Build a strict, scoped pentest task
#         - Inject into the original 'user_input' component so the existing agent flow is reused
#         """
#         # Map component references (these are the component objects stored in webui_manager)
#         url_comp = webui_manager.get_component_by_id("browser_use_agent.url_input") or tab_components["url_input"]
#         pmode_comp = webui_manager.get_component_by_id("browser_use_agent.pentest_mode") or tab_components["pentest_mode"]
#         profile_comp = webui_manager.get_component_by_id("browser_use_agent.profile") or tab_components["profile"]
#         modules_comp = webui_manager.get_component_by_id("browser_use_agent.modules") or tab_components["modules"]
#         depth_comp = webui_manager.get_component_by_id("browser_use_agent.depth") or tab_components["depth"]
#         override_comp = webui_manager.get_component_by_id("browser_use_agent.pentester_prompt_override") or tab_components["pentester_prompt_override"]
#         original_user_input_comp = webui_manager.get_component_by_id("browser_use_agent.user_input")

#         url_val = components_dict.get(url_comp, "") if url_comp in components_dict else components_dict.get(tab_components["url_input"], "")
#         pentest_enabled = components_dict.get(pmode_comp, True) if pmode_comp in components_dict else True
#         profile_val = components_dict.get(profile_comp, "full")
#         modules_val = components_dict.get(modules_comp, [])
#         depth_val = components_dict.get(depth_comp, 5)
#         override_prompt_val = components_dict.get(override_comp, "").strip() if override_comp in components_dict else ""

#         # If pentest mode is enabled, require a valid URL
#         if pentest_enabled:
#             if not url_val or not isinstance(url_val, str) or not url_re.match(url_val.strip()):
#                 # append friendly error to chat history and return
#                 webui_manager.bu_chat_history.append({"role": "assistant", "content": "**Invalid URL** — please enter a valid URL such as https://example.com"})
#                 yield {tab_components["chatbot"]: gr.update(value=webui_manager.bu_chat_history)}
#                 return

#             # Build a strict pentest task string
#             modules_str = ", ".join(modules_val) if modules_val else "all-recon-and-vuln-modules"
#             task = (
#                 f"Perform a professional, scoped penetration test on the single target: {url_val.strip()}. "
#                 f"Scope: do NOT attack systems outside this host or its subdomains. "
#                 f"Profile: {profile_val}. Modules: {modules_str}. Depth: {depth_val}. "
#                 f"Provide step-by-step actions taken, proof (screenshots / request snippets / response evidence), "
#                 f"CVEs or vulnerabilities found, risk rating, and clear remediation instructions. "
#                 f"Be concise, technical, and structured. Only operate within the given scope."
#             )

#             # If user supplied an override system prompt, apply it via the agent settings
#             if override_prompt_val:
#                 # Try to set the agent_settings.override_system_prompt component if exists
#                 try:
#                     override_comp_from_mgr = webui_manager.id_to_component.get("agent_settings.override_system_prompt")
#                     if override_comp_from_mgr:
#                         # inject into the components dict if possible so the agent picks it up when initializing
#                         components_dict[override_comp_from_mgr] = override_prompt_val
#                 except Exception:
#                     # fallback: append the override to the beginning of the task for LLM context
#                     task = f"{override_prompt_val}\n\n{task}"

#             # Inject the constructed task into the original `user_input` component location so existing handlers pick it up
#             if original_user_input_comp:
#                 components_dict[original_user_input_comp] = task
#             else:
#                 # If original user_input not available, append to chat for transparency and set a hidden fallback
#                 webui_manager.bu_chat_history.append({"role": "assistant", "content": "**Warning**: internal user_input component missing; task will be shown here."})
#                 webui_manager.bu_chat_history.append({"role": "assistant", "content": task})
#                 yield {tab_components["chatbot"]: gr.update(value=webui_manager.bu_chat_history)}
#                 return

#             # Now call the existing handler (streams run_agent_task) using the mutated components_dict
#             async for update in handle_submit(webui_manager, components_dict):
#                 yield update

#         else:
#             # Pentest Mode is OFF: fall back to the original submit handler (allow free text)
#             # Make sure original user_input value is present in components_dict; if not return an error
#             if not original_user_input_comp:
#                 webui_manager.bu_chat_history.append({"role": "assistant", "content": "**Internal Error**: user_input component not found."})
#                 yield {tab_components["chatbot"]: gr.update(value=webui_manager.bu_chat_history)}
#                 return

#             async for update in handle_submit(webui_manager, components_dict):
#                 yield update

#     async def stop_wrapper() -> AsyncGenerator[Dict[Component, Any], None]:
#         update_dict = await handle_stop(webui_manager)
#         yield update_dict

#     async def pause_resume_wrapper() -> AsyncGenerator[Dict[Component, Any], None]:
#         update_dict = await handle_pause_resume(webui_manager)
#         yield update_dict

#     async def clear_wrapper() -> AsyncGenerator[Dict[Component, Any], None]:
#         update_dict = await handle_clear(webui_manager)
#         yield update_dict

#     # Connect events. We include all managed components as inputs to allow submit_wrapper to inspect them.
#     run_button.click(
#         fn=submit_wrapper, inputs=all_managed_components, outputs=run_tab_outputs, trigger_mode="multiple"
#     )
#     # Also let users press Enter in the URL textbox to start
#     url_input.submit(
#         fn=submit_wrapper, inputs=all_managed_components, outputs=run_tab_outputs
#     )
#     stop_button.click(fn=stop_wrapper, inputs=None, outputs=run_tab_outputs)
#     pause_resume_button.click(fn=pause_resume_wrapper, inputs=None, outputs=run_tab_outputs)
#     clear_button.click(fn=clear_wrapper, inputs=None, outputs=run_tab_outputs)





import asyncio
import json
import logging
import os
import uuid
from typing import Any, AsyncGenerator, Dict, Optional

import gradio as gr

# from browser_use.agent.service import Agent
from browser_use.agent.views import (
    AgentHistoryList,
    AgentOutput,
)
from browser_use.browser.browser import BrowserConfig
from browser_use.browser.context import BrowserContext, BrowserContextConfig
from browser_use.browser.views import BrowserState
from gradio.components import Component
from langchain_core.language_models.chat_models import BaseChatModel

from src.agent.browser_use.browser_use_agent import BrowserUseAgent
from src.browser.custom_browser import CustomBrowser
from src.controller.custom_controller import CustomController
from src.utils import llm_provider
from src.webui.webui_manager import WebuiManager

logger = logging.getLogger(__name__)


# --- Helper Functions --- (Defined at module level)


async def _initialize_llm(
        provider: Optional[str],
        model_name: Optional[str],
        temperature: float,
        base_url: Optional[str],
        api_key: Optional[str],
        num_ctx: Optional[int] = None,
) -> Optional[BaseChatModel]:
    """Initializes the LLM based on settings. Returns None if provider/model is missing."""
    if not provider or not model_name:
        logger.info("LLM Provider or Model Name not specified, LLM will be None.")
        return None
    try:
        # Use your actual LLM provider logic here
        logger.info(
            f"Initializing LLM: Provider={provider}, Model={model_name}, Temp={temperature}"
        )
        # Example using a placeholder function
        llm = llm_provider.get_llm_model(
            provider=provider,
            model_name=model_name,
            temperature=temperature,
            base_url=base_url or None,
            api_key=api_key or None,
            # Add other relevant params like num_ctx for ollama
            num_ctx=num_ctx if provider == "ollama" else None,
        )
        return llm
    except Exception as e:
        logger.error(f"Failed to initialize LLM: {e}", exc_info=True)
        gr.Warning(
            f"Failed to initialize LLM '{model_name}' for provider '{provider}'. Please check settings. Error: {e}"
        )
        return None


def _get_config_value(
        webui_manager: WebuiManager,
        comp_dict: Dict[gr.components.Component, Any],
        comp_id_suffix: str,
        default: Any = None,
) -> Any:
    """Safely get value from component dictionary using its ID suffix relative to the tab."""
    # Assumes component ID format is "tab_name.comp_name"
    tab_name = "browser_use_agent"  # Hardcode or derive if needed
    comp_id = f"{tab_name}.{comp_id_suffix}"
    # Need to find the component object first using the ID from the manager
    try:
        comp = webui_manager.get_component_by_id(comp_id)
        return comp_dict.get(comp, default)
    except KeyError:
        # Try accessing settings tabs as well
        for prefix in ["agent_settings", "browser_settings"]:
            try:
                comp_id = f"{prefix}.{comp_id_suffix}"
                comp = webui_manager.get_component_by_id(comp_id)
                return comp_dict.get(comp, default)
            except KeyError:
                continue
        logger.warning(
            f"Component with suffix '{comp_id_suffix}' not found in manager for value lookup."
        )
        return default


def _format_agent_output(model_output: AgentOutput) -> str:
    """Formats AgentOutput for display in the chatbot using JSON."""
    content = ""
    if model_output:
        try:
            # Directly use model_dump if actions and current_state are Pydantic models
            action_dump = [
                action.model_dump(exclude_none=True) for action in model_output.action
            ]

            state_dump = model_output.current_state.model_dump(exclude_none=True)
            model_output_dump = {
                "current_state": state_dump,
                "action": action_dump,
            }
            # Dump to JSON string with indentation
            json_string = json.dumps(model_output_dump, indent=4, ensure_ascii=False)
            # Wrap in <pre><code> for proper display in HTML
            content = f"<pre><code class='language-json'>{json_string}</code></pre>"

        except AttributeError as ae:
            logger.error(
                f"AttributeError during model dump: {ae}. Check if 'action' or 'current_state' or their items support 'model_dump'."
            )
            content = f"<pre><code>Error: Could not format agent output (AttributeError: {ae}).\nRaw output: {str(model_output)}</code></pre>"
        except Exception as e:
            logger.error(f"Error formatting agent output: {e}", exc_info=True)
            # Fallback to simple string representation on error
            content = f"<pre><code>Error formatting agent output.\nRaw output:\n{str(model_output)}</code></pre>"

    return content.strip()


# --- Updated Callback Implementation ---


async def _handle_new_step(
        webui_manager: WebuiManager, state: BrowserState, output: AgentOutput, step_num: int
):
    """Callback for each step taken by the agent, including screenshot display."""

    # Use the correct chat history attribute name from the user's code
    if not hasattr(webui_manager, "bu_chat_history"):
        logger.error(
            "Attribute 'bu_chat_history' not found in webui_manager! Cannot add chat message."
        )
        # Initialize it maybe? Or raise an error? For now, log and potentially skip chat update.
        webui_manager.bu_chat_history = []  # Initialize if missing (consider if this is the right place)
        # return # Or stop if this is critical
    step_num -= 1
    logger.info(f"Step {step_num} completed.")

    # --- Screenshot Handling ---
    screenshot_html = ""
    # Ensure state.screenshot exists and is not empty before proceeding
    # Use getattr for safer access
    screenshot_data = getattr(state, "screenshot", None)
    if screenshot_data:
        try:
            # Basic validation: check if it looks like base64
            if (
                    isinstance(screenshot_data, str) and len(screenshot_data) > 100
            ):  # Arbitrary length check
                # *** UPDATED STYLE: Modern card-style with shadow ***
                img_tag = f'''<div style="margin: 15px 0; padding: 15px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 12px; box-shadow: 0 8px 16px rgba(0,0,0,0.1);">
                    <img src="data:image/jpeg;base64,{screenshot_data}" alt="Step {step_num} Screenshot" 
                    style="max-width: 100%; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.2);" />
                </div>'''
                screenshot_html = img_tag + "<br/>"
            else:
                logger.warning(
                    f"Screenshot for step {step_num} seems invalid (type: {type(screenshot_data)}, len: {len(screenshot_data) if isinstance(screenshot_data, str) else 'N/A'})."
                )
                screenshot_html = "**[Invalid screenshot data]**<br/>"

        except Exception as e:
            logger.error(
                f"Error processing or formatting screenshot for step {step_num}: {e}",
                exc_info=True,
            )
            screenshot_html = "**[Error displaying screenshot]**<br/>"
    else:
        logger.debug(f"No screenshot available for step {step_num}.")

    # --- Format Agent Output ---
    formatted_output = _format_agent_output(output)  # Use the updated function

    # --- Combine and Append to Chat ---
    step_header = f"<div style='background: linear-gradient(90deg, #11998e 0%, #38ef7d 100%); padding: 10px; border-radius: 8px; color: white; font-weight: bold; margin: 10px 0;'>🔍 Step {step_num}</div>"
    # Combine header, image (with line break), and JSON block
    final_content = step_header + screenshot_html + formatted_output

    chat_message = {
        "role": "assistant",
        "content": final_content.strip(),  # Remove leading/trailing whitespace
    }

    # Append to the correct chat history list
    webui_manager.bu_chat_history.append(chat_message)

    await asyncio.sleep(0.05)


def _handle_done(webui_manager: WebuiManager, history: AgentHistoryList):
    """Callback when the agent finishes the task (success or failure)."""
    logger.info(
        f"Agent task finished. Duration: {history.total_duration_seconds():.2f}s, Tokens: {history.total_input_tokens()}"
    )
    final_summary = "<div style='background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); padding: 20px; border-radius: 12px; color: white; margin: 15px 0;'>"
    final_summary += "<h3 style='margin: 0 0 10px 0;'>✅ Task Completed</h3>"
    final_summary += f"<p style='margin: 5px 0;'>⏱️ Duration: {history.total_duration_seconds():.2f} seconds</p>"
    final_summary += f"<p style='margin: 5px 0;'>🎯 Total Input Tokens: {history.total_input_tokens()}</p>"

    final_result = history.final_result()
    if final_result:
        final_summary += f"<p style='margin: 5px 0;'>📊 Final Result: {final_result}</p>"

    errors = history.errors()
    if errors and any(errors):
        final_summary += f"<p style='margin: 5px 0;'>⚠️ <strong>Errors:</strong></p><pre style='background: rgba(255,255,255,0.2); padding: 10px; border-radius: 6px; margin-top: 10px;'>{errors}</pre>"
    else:
        final_summary += "<p style='margin: 5px 0;'>✨ Status: Success</p>"
    
    final_summary += "</div>"

    webui_manager.bu_chat_history.append(
        {"role": "assistant", "content": final_summary}
    )


async def _ask_assistant_callback(
        webui_manager: WebuiManager, query: str, browser_context: BrowserContext
) -> Dict[str, Any]:
    """Callback triggered by the agent's ask_for_assistant action."""
    logger.info("Agent requires assistance. Waiting for user input.")

    if not hasattr(webui_manager, "_chat_history"):
        logger.error("Chat history not found in webui_manager during ask_assistant!")
        return {"response": "Internal Error: Cannot display help request."}

    help_message = f"""<div style='background: linear-gradient(135deg, #fa709a 0%, #fee140 100%); padding: 20px; border-radius: 12px; margin: 15px 0; box-shadow: 0 4px 12px rgba(0,0,0,0.15);'>
        <h3 style='margin: 0 0 10px 0; color: #333;'>🤝 Need Your Help!</h3>
        <p style='color: #555; margin: 10px 0;'>{query}</p>
        <p style='color: #666; margin: 10px 0; font-size: 0.9em;'>Please provide information or perform the required action in the browser, then type your response/confirmation below and click 'Submit Response'.</p>
    </div>"""

    webui_manager.bu_chat_history.append(
        {
            "role": "assistant",
            "content": help_message,
        }
    )

    # Use state stored in webui_manager
    webui_manager.bu_response_event = asyncio.Event()
    webui_manager.bu_user_help_response = None  # Reset previous response

    try:
        logger.info("Waiting for user response event...")
        await asyncio.wait_for(
            webui_manager.bu_response_event.wait(), timeout=3600.0
        )  # Long timeout
        logger.info("User response event received.")
    except asyncio.TimeoutError:
        logger.warning("Timeout waiting for user assistance.")
        webui_manager.bu_chat_history.append(
            {
                "role": "assistant",
                "content": "<div style='background: #ff6b6b; color: white; padding: 15px; border-radius: 8px;'>⏰ <strong>Timeout:</strong> No response received. Trying to proceed.</div>",
            }
        )
        webui_manager.bu_response_event = None  # Clear the event
        return {"response": "Timeout: User did not respond."}  # Inform the agent

    response = webui_manager.bu_user_help_response
    webui_manager.bu_chat_history.append(
        {"role": "user", "content": response}
    )  # Show user response in chat
    webui_manager.bu_response_event = (
        None  # Clear the event for the next potential request
    )
    return {"response": response}


# --- Core Agent Execution Logic --- (Needs access to webui_manager)


async def run_agent_task(
        webui_manager: WebuiManager, components: Dict[gr.components.Component, Any]
) -> AsyncGenerator[Dict[gr.components.Component, Any], None]:
    """Handles the entire lifecycle of initializing and running the agent."""

    # --- Get Components ---
    # Need handles to specific UI components to update them
    user_input_comp = webui_manager.get_component_by_id("browser_use_agent.user_input")
    run_button_comp = webui_manager.get_component_by_id("browser_use_agent.run_button")
    stop_button_comp = webui_manager.get_component_by_id(
        "browser_use_agent.stop_button"
    )
    pause_resume_button_comp = webui_manager.get_component_by_id(
        "browser_use_agent.pause_resume_button"
    )
    clear_button_comp = webui_manager.get_component_by_id(
        "browser_use_agent.clear_button"
    )
    chatbot_comp = webui_manager.get_component_by_id("browser_use_agent.chatbot")
    history_file_comp = webui_manager.get_component_by_id(
        "browser_use_agent.agent_history_file"
    )
    gif_comp = webui_manager.get_component_by_id("browser_use_agent.recording_gif")
    browser_view_comp = webui_manager.get_component_by_id(
        "browser_use_agent.browser_view"
    )

    # --- 1. Get Task and Initial UI Update ---
    task = components.get(user_input_comp, "").strip()
    if not task:
        gr.Warning("Please enter a task.")
        yield {run_button_comp: gr.update(interactive=True)}
        return

    # Set running state indirectly via _current_task
    webui_manager.bu_chat_history.append({"role": "user", "content": task})

    yield {
        user_input_comp: gr.Textbox(
            value="", interactive=False, placeholder="Agent is running..."
        ),
        run_button_comp: gr.Button(value="⏳ Running...", interactive=False),
        stop_button_comp: gr.Button(interactive=True),
        pause_resume_button_comp: gr.Button(value="⏸️ Pause", interactive=True),
        clear_button_comp: gr.Button(interactive=False),
        chatbot_comp: gr.update(value=webui_manager.bu_chat_history),
        history_file_comp: gr.update(value=None),
        gif_comp: gr.update(value=None),
    }

    # --- Agent Settings ---
    # Access settings values via components dict, getting IDs from webui_manager
    def get_setting(key, default=None):
        comp = webui_manager.id_to_component.get(f"agent_settings.{key}")
        return components.get(comp, default) if comp else default

    override_system_prompt = get_setting("override_system_prompt") or None
    extend_system_prompt = get_setting("extend_system_prompt") or None
    llm_provider_name = get_setting(
        "llm_provider", None
    )  # Default to None if not found
    llm_model_name = get_setting("llm_model_name", None)
    llm_temperature = get_setting("llm_temperature", 0.6)
    use_vision = get_setting("use_vision", True)
    ollama_num_ctx = get_setting("ollama_num_ctx", 16000)
    llm_base_url = get_setting("llm_base_url") or None
    llm_api_key = get_setting("llm_api_key") or None
    max_steps = get_setting("max_steps", 100)
    max_actions = get_setting("max_actions", 10)
    max_input_tokens = get_setting("max_input_tokens", 128000)
    tool_calling_str = get_setting("tool_calling_method", "auto")
    tool_calling_method = tool_calling_str if tool_calling_str != "None" else None
    mcp_server_config_comp = webui_manager.id_to_component.get(
        "agent_settings.mcp_server_config"
    )
    mcp_server_config_str = (
        components.get(mcp_server_config_comp) if mcp_server_config_comp else None
    )
    mcp_server_config = (
        json.loads(mcp_server_config_str) if mcp_server_config_str else None
    )

    # Planner LLM Settings (Optional)
    planner_llm_provider_name = get_setting("planner_llm_provider") or None
    planner_llm = None
    planner_use_vision = False
    if planner_llm_provider_name:
        planner_llm_model_name = get_setting("planner_llm_model_name")
        planner_llm_temperature = get_setting("planner_llm_temperature", 0.6)
        planner_ollama_num_ctx = get_setting("planner_ollama_num_ctx", 16000)
        planner_llm_base_url = get_setting("planner_llm_base_url") or None
        planner_llm_api_key = get_setting("planner_llm_api_key") or None
        planner_use_vision = get_setting("planner_use_vision", False)

        planner_llm = await _initialize_llm(
            planner_llm_provider_name,
            planner_llm_model_name,
            planner_llm_temperature,
            planner_llm_base_url,
            planner_llm_api_key,
            planner_ollama_num_ctx if planner_llm_provider_name == "ollama" else None,
        )

    # --- Browser Settings ---
    def get_browser_setting(key, default=None):
        comp = webui_manager.id_to_component.get(f"browser_settings.{key}")
        return components.get(comp, default) if comp else default

    browser_binary_path = get_browser_setting("browser_binary_path") or None
    browser_user_data_dir = get_browser_setting("browser_user_data_dir") or None
    use_own_browser = get_browser_setting(
        "use_own_browser", False
    )  # Logic handled by CDP/WSS presence
    keep_browser_open = get_browser_setting("keep_browser_open", False)
    headless = get_browser_setting("headless", False)
    disable_security = get_browser_setting("disable_security", False)
    window_w = int(get_browser_setting("window_w", 1280))
    window_h = int(get_browser_setting("window_h", 1100))
    cdp_url = get_browser_setting("cdp_url") or None
    wss_url = get_browser_setting("wss_url") or None
    save_recording_path = get_browser_setting("save_recording_path") or None
    save_trace_path = get_browser_setting("save_trace_path") or None
    save_agent_history_path = get_browser_setting(
        "save_agent_history_path", "./tmp/agent_history"
    )
    save_download_path = get_browser_setting("save_download_path", "./tmp/downloads")

    stream_vw = 70
    stream_vh = int(70 * window_h // window_w)

    os.makedirs(save_agent_history_path, exist_ok=True)
    if save_recording_path:
        os.makedirs(save_recording_path, exist_ok=True)
    if save_trace_path:
        os.makedirs(save_trace_path, exist_ok=True)
    if save_download_path:
        os.makedirs(save_download_path, exist_ok=True)

    # --- 2. Initialize LLM ---
    main_llm = await _initialize_llm(
        llm_provider_name,
        llm_model_name,
        llm_temperature,
        llm_base_url,
        llm_api_key,
        ollama_num_ctx if llm_provider_name == "ollama" else None,
    )

    # Pass the webui_manager instance to the callback when wrapping it
    async def ask_callback_wrapper(
            query: str, browser_context: BrowserContext
    ) -> Dict[str, Any]:
        return await _ask_assistant_callback(webui_manager, query, browser_context)

    if not webui_manager.bu_controller:
        webui_manager.bu_controller = CustomController(
            ask_assistant_callback=ask_callback_wrapper
        )
        await webui_manager.bu_controller.setup_mcp_client(mcp_server_config)

    # --- 4. Initialize Browser and Context ---
    should_close_browser_on_finish = not keep_browser_open

    try:
        # Close existing resources if not keeping open
        if not keep_browser_open:
            if webui_manager.bu_browser_context:
                logger.info("Closing previous browser context.")
                await webui_manager.bu_browser_context.close()
                webui_manager.bu_browser_context = None
            if webui_manager.bu_browser:
                logger.info("Closing previous browser.")
                await webui_manager.bu_browser.close()
                webui_manager.bu_browser = None

        # Create Browser if needed
        if not webui_manager.bu_browser:
            logger.info("Launching new browser instance.")
            extra_args = []
            if use_own_browser:
                browser_binary_path = os.getenv("BROWSER_PATH", None) or browser_binary_path
                if browser_binary_path == "":
                    browser_binary_path = None
                browser_user_data = browser_user_data_dir or os.getenv("BROWSER_USER_DATA", None)
                if browser_user_data:
                    extra_args += [f"--user-data-dir={browser_user_data}"]
            else:
                browser_binary_path = None

            webui_manager.bu_browser = CustomBrowser(
                config=BrowserConfig(
                    headless=headless,
                    disable_security=disable_security,
                    browser_binary_path=browser_binary_path,
                    extra_browser_args=extra_args,
                    wss_url=wss_url,
                    cdp_url=cdp_url,
                    new_context_config=BrowserContextConfig(
                        window_width=window_w,
                        window_height=window_h,
                    )
                )
            )

        # Create Context if needed
        if not webui_manager.bu_browser_context:
            logger.info("Creating new browser context.")
            context_config = BrowserContextConfig(
                trace_path=save_trace_path if save_trace_path else None,
                save_recording_path=save_recording_path
                if save_recording_path
                else None,
                save_downloads_path=save_download_path if save_download_path else None,
                window_height=window_h,
                window_width=window_w,
            )
            if not webui_manager.bu_browser:
                raise ValueError("Browser not initialized, cannot create context.")
            webui_manager.bu_browser_context = (
                await webui_manager.bu_browser.new_context(config=context_config)
            )

        # --- 5. Initialize or Update Agent ---
        webui_manager.bu_agent_task_id = str(uuid.uuid4())  # New ID for this task run
        os.makedirs(
            os.path.join(save_agent_history_path, webui_manager.bu_agent_task_id),
            exist_ok=True,
        )
        history_file = os.path.join(
            save_agent_history_path,
            webui_manager.bu_agent_task_id,
            f"{webui_manager.bu_agent_task_id}.json",
        )
        gif_path = os.path.join(
            save_agent_history_path,
            webui_manager.bu_agent_task_id,
            f"{webui_manager.bu_agent_task_id}.gif",
        )

        # Pass the webui_manager to callbacks when wrapping them
        async def step_callback_wrapper(
                state: BrowserState, output: AgentOutput, step_num: int
        ):
            await _handle_new_step(webui_manager, state, output, step_num)

        def done_callback_wrapper(history: AgentHistoryList):
            _handle_done(webui_manager, history)

        if not webui_manager.bu_agent:
            logger.info(f"Initializing new agent for task: {task}")
            if not webui_manager.bu_browser or not webui_manager.bu_browser_context:
                raise ValueError(
                    "Browser or Context not initialized, cannot create agent."
                )
            webui_manager.bu_agent = BrowserUseAgent(
                task=task,
                llm=main_llm,
                browser=webui_manager.bu_browser,
                browser_context=webui_manager.bu_browser_context,
                controller=webui_manager.bu_controller,
                register_new_step_callback=step_callback_wrapper,
                register_done_callback=done_callback_wrapper,
                use_vision=use_vision,
                override_system_message=override_system_prompt,
                extend_system_message=extend_system_prompt,
                max_input_tokens=max_input_tokens,
                max_actions_per_step=max_actions,
                tool_calling_method=tool_calling_method,
                planner_llm=planner_llm,
                use_vision_for_planner=planner_use_vision if planner_llm else False,
                source="webui",
            )
            webui_manager.bu_agent.state.agent_id = webui_manager.bu_agent_task_id
            webui_manager.bu_agent.settings.generate_gif = gif_path
        else:
            webui_manager.bu_agent.state.agent_id = webui_manager.bu_agent_task_id
            webui_manager.bu_agent.add_new_task(task)
            webui_manager.bu_agent.settings.generate_gif = gif_path
            webui_manager.bu_agent.browser = webui_manager.bu_browser
            webui_manager.bu_agent.browser_context = webui_manager.bu_browser_context
            webui_manager.bu_agent.controller = webui_manager.bu_controller

        # --- 6. Run Agent Task and Stream Updates ---
        agent_run_coro = webui_manager.bu_agent.run(max_steps=max_steps)
        agent_task = asyncio.create_task(agent_run_coro)
        webui_manager.bu_current_task = agent_task  # Store the task

        last_chat_len = len(webui_manager.bu_chat_history)
        while not agent_task.done():
            is_paused = webui_manager.bu_agent.state.paused
            is_stopped = webui_manager.bu_agent.state.stopped

            # Check for pause state
            if is_paused:
                yield {
                    pause_resume_button_comp: gr.update(
                        value="▶️ Resume", interactive=True
                    ),
                    stop_button_comp: gr.update(interactive=True),
                }
                # Wait until pause is released or task is stopped/done
                while is_paused and not agent_task.done():
                    # Re-check agent state in loop
                    is_paused = webui_manager.bu_agent.state.paused
                    is_stopped = webui_manager.bu_agent.state.stopped
                    if is_stopped:  # Stop signal received while paused
                        break
                    await asyncio.sleep(0.2)

                if (
                        agent_task.done() or is_stopped
                ):  # If stopped or task finished while paused
                    break

                # If resumed, yield UI update
                yield {
                    pause_resume_button_comp: gr.update(
                        value="⏸️ Pause", interactive=True
                    ),
                    run_button_comp: gr.update(
                        value="⏳ Running...", interactive=False
                    ),
                }

            # Check if agent stopped itself or stop button was pressed (which sets agent.state.stopped)
            if is_stopped:
                logger.info("Agent has stopped (internally or via stop button).")
                if not agent_task.done():
                    # Ensure the task coroutine finishes if agent just set flag
                    try:
                        await asyncio.wait_for(
                            agent_task, timeout=1.0
                        )  # Give it a moment to exit run()
                    except asyncio.TimeoutError:
                        logger.warning(
                            "Agent task did not finish quickly after stop signal, cancelling."
                        )
                        agent_task.cancel()
                    except Exception:  # Catch task exceptions if it errors on stop
                        pass
                break  # Exit the streaming loop

            # Check if agent is asking for help (via response_event)
            update_dict = {}
            if webui_manager.bu_response_event is not None:
                update_dict = {
                    user_input_comp: gr.update(
                        placeholder="Agent needs help. Enter response and submit.",
                        interactive=True,
                    ),
                    run_button_comp: gr.update(
                        value="✔️ Submit Response", interactive=True
                    ),
                    pause_resume_button_comp: gr.update(interactive=False),
                    stop_button_comp: gr.update(interactive=False),
                    chatbot_comp: gr.update(value=webui_manager.bu_chat_history),
                }
                last_chat_len = len(webui_manager.bu_chat_history)
                yield update_dict
                # Wait until response is submitted or task finishes
                await webui_manager.bu_response_event.wait()

                # Restore UI after response submitted or if task ended unexpectedly
                if not agent_task.done():
                    yield {
                        user_input_comp: gr.update(
                            placeholder="Agent is running...", interactive=False
                        ),
                        run_button_comp: gr.update(
                            value="⏳ Running...", interactive=False
                        ),
                        pause_resume_button_comp: gr.update(interactive=True),
                        stop_button_comp: gr.update(interactive=True),
                    }
                else:
                    break  # Task finished while waiting for response

            # Update Chatbot if new messages arrived via callbacks
            if len(webui_manager.bu_chat_history) > last_chat_len:
                update_dict[chatbot_comp] = gr.update(
                    value=webui_manager.bu_chat_history
                )
                last_chat_len = len(webui_manager.bu_chat_history)

            # Update Browser View
            if headless and webui_manager.bu_browser_context:
                try:
                    screenshot_b64 = (
                        await webui_manager.bu_browser_context.take_screenshot()
                    )
                    if screenshot_b64:
                        html_content = f'''<div style="padding: 15px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 12px; box-shadow: 0 8px 16px rgba(0,0,0,0.1);">
                            <img src="data:image/jpeg;base64,{screenshot_b64}" style="width:100%; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.2);" />
                        </div>'''
                        update_dict[browser_view_comp] = gr.update(
                            value=html_content, visible=True
                        )
                    else:
                        html_content = f"<div style='display: flex; align-items: center; justify-content: center; height: 400px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 12px; color: white; font-size: 1.5em;'>⏳ Waiting for browser session...</div>"
                        update_dict[browser_view_comp] = gr.update(
                            value=html_content, visible=True
                        )
                except Exception as e:
                    logger.debug(f"Failed to capture screenshot: {e}")
                    update_dict[browser_view_comp] = gr.update(
                        value="<div style='display: flex; align-items: center; justify-content: center; height: 400px; background: #ff6b6b; border-radius: 12px; color: white; font-size: 1.2em;'>⚠️ Error loading view</div>",
                        visible=True,
                    )
            else:
                update_dict[browser_view_comp] = gr.update(visible=False)

            # Yield accumulated updates
            if update_dict:
                yield update_dict

            await asyncio.sleep(0.1)  # Polling interval

        # --- 7. Task Finalization ---
        webui_manager.bu_agent.state.paused = False
        webui_manager.bu_agent.state.stopped = False
        final_update = {}
        try:
            logger.info("Agent task completing...")
            # Await the task ensure completion and catch exceptions if not already caught
            if not agent_task.done():
                await agent_task  # Retrieve result/exception
            elif agent_task.exception():  # Check if task finished with exception
                agent_task.result()  # Raise the exception to be caught below
            logger.info("Agent task completed processing.")

            logger.info(f"Explicitly saving agent history to: {history_file}")
            webui_manager.bu_agent.save_history(history_file)

            if os.path.exists(history_file):
                final_update[history_file_comp] = gr.File(value=history_file)

            if gif_path and os.path.exists(gif_path):
                logger.info(f"GIF found at: {gif_path}")
                final_update[gif_comp] = gr.Image(value=gif_path)

        except asyncio.CancelledError:
            logger.info("Agent task was cancelled.")
            if not any(
                    "Cancelled" in msg.get("content", "")
                    for msg in webui_manager.bu_chat_history
                    if msg.get("role") == "assistant"
            ):
                webui_manager.bu_chat_history.append(
                    {"role": "assistant", "content": "<div style='background: #ffa500; color: white; padding: 15px; border-radius: 8px; margin: 10px 0;'>⚠️ <strong>Task Cancelled</strong></div>"}
                )
            final_update[chatbot_comp] = gr.update(value=webui_manager.bu_chat_history)
        except Exception as e:
            logger.error(f"Error during agent execution: {e}", exc_info=True)
            error_message = (
                f"<div style='background: #ff6b6b; color: white; padding: 20px; border-radius: 12px; margin: 15px 0;'><h3 style='margin: 0 0 10px 0;'>❌ Agent Execution Error</h3><pre style='background: rgba(255,255,255,0.2); padding: 10px; border-radius: 6px; overflow-x: auto;'>{type(e).__name__}: {e}</pre></div>"
            )
            if not any(
                    error_message in msg.get("content", "")
                    for msg in webui_manager.bu_chat_history
                    if msg.get("role") == "assistant"
            ):
                webui_manager.bu_chat_history.append(
                    {"role": "assistant", "content": error_message}
                )
            final_update[chatbot_comp] = gr.update(value=webui_manager.bu_chat_history)
            gr.Error(f"Agent execution failed: {e}")

        finally:
            webui_manager.bu_current_task = None  # Clear the task reference

            # Close browser/context if requested
            if should_close_browser_on_finish:
                if webui_manager.bu_browser_context:
                    logger.info("Closing browser context after task.")
                    await webui_manager.bu_browser_context.close()
                    webui_manager.bu_browser_context = None
                if webui_manager.bu_browser:
                    logger.info("Closing browser after task.")
                    await webui_manager.bu_browser.close()
                    webui_manager.bu_browser = None

            # --- 8. Final UI Update ---
            final_update.update(
                {
                    user_input_comp: gr.update(
                        value="",
                        interactive=True,
                        placeholder="Enter your next task...",
                    ),
                    run_button_comp: gr.update(value="▶️ Submit Task", interactive=True),
                    stop_button_comp: gr.update(value="⏹️ Stop", interactive=False),
                    pause_resume_button_comp: gr.update(
                        value="⏸️ Pause", interactive=False
                    ),
                    clear_button_comp: gr.update(interactive=True),
                    # Ensure final chat history is shown
                    chatbot_comp: gr.update(value=webui_manager.bu_chat_history),
                }
            )
            yield final_update

    except Exception as e:
        # Catch errors during setup (before agent run starts)
        logger.error(f"Error setting up agent task: {e}", exc_info=True)
        webui_manager.bu_current_task = None  # Ensure state is reset
        yield {
            user_input_comp: gr.update(
                interactive=True, placeholder="Error during setup. Enter task..."
            ),
            run_button_comp: gr.update(value="▶️ Submit Task", interactive=True),
            stop_button_comp: gr.update(value="⏹️ Stop", interactive=False),
            pause_resume_button_comp: gr.update(value="⏸️ Pause", interactive=False),
            clear_button_comp: gr.update(interactive=True),
            chatbot_comp: gr.update(
                value=webui_manager.bu_chat_history
                      + [{"role": "assistant", "content": f"<div style='background: #ff6b6b; color: white; padding: 20px; border-radius: 12px;'><h3 style='margin: 0 0 10px 0;'>❌ Setup Error</h3><p>{e}</p></div>"}]
            ),
        }


# --- Button Click Handlers --- (Need access to webui_manager)


async def handle_submit(
        webui_manager: WebuiManager, components: Dict[gr.components.Component, Any]
):
    """Handles clicks on the main 'Submit' button."""
    user_input_comp = webui_manager.get_component_by_id("browser_use_agent.user_input")
    user_input_value = components.get(user_input_comp, "").strip()

    # Check if waiting for user assistance
    if webui_manager.bu_response_event and not webui_manager.bu_response_event.is_set():
        logger.info(f"User submitted assistance: {user_input_value}")
        webui_manager.bu_user_help_response = (
            user_input_value if user_input_value else "User provided no text response."
        )
        webui_manager.bu_response_event.set()
        # UI updates handled by the main loop reacting to the event being set
        yield {
            user_input_comp: gr.update(
                value="",
                interactive=False,
                placeholder="Waiting for agent to continue...",
            ),
            webui_manager.get_component_by_id(
                "browser_use_agent.run_button"
            ): gr.update(value="⏳ Running...", interactive=False),
        }
    # Check if a task is currently running (using _current_task)
    elif webui_manager.bu_current_task and not webui_manager.bu_current_task.done():
        logger.warning(
            "Submit button clicked while agent is already running and not asking for help."
        )
        gr.Info("Agent is currently running. Please wait or use Stop/Pause.")
        yield {}  # No change
    else:
        # Handle submission for a new task
        logger.info("Submit button clicked for new task.")
        # Use async generator to stream updates from run_agent_task
        async for update in run_agent_task(webui_manager, components):
            yield update


async def handle_stop(webui_manager: WebuiManager):
    """Handles clicks on the 'Stop' button."""
    logger.info("Stop button clicked.")
    agent = webui_manager.bu_agent
    task = webui_manager.bu_current_task

    if agent and task and not task.done():
        # Signal the agent to stop by setting its internal flag
        agent.state.stopped = True
        agent.state.paused = False  # Ensure not paused if stopped
        return {
            webui_manager.get_component_by_id(
                "browser_use_agent.stop_button"
            ): gr.update(interactive=False, value="⏹️ Stopping..."),
            webui_manager.get_component_by_id(
                "browser_use_agent.pause_resume_button"
            ): gr.update(interactive=False),
            webui_manager.get_component_by_id(
                "browser_use_agent.run_button"
            ): gr.update(interactive=False),
        }
    else:
        logger.warning("Stop clicked but agent is not running or task is already done.")
        # Reset UI just in case it's stuck
        return {
            webui_manager.get_component_by_id(
                "browser_use_agent.run_button"
            ): gr.update(interactive=True),
            webui_manager.get_component_by_id(
                "browser_use_agent.stop_button"
            ): gr.update(interactive=False),
            webui_manager.get_component_by_id(
                "browser_use_agent.pause_resume_button"
            ): gr.update(interactive=False),
            webui_manager.get_component_by_id(
                "browser_use_agent.clear_button"
            ): gr.update(interactive=True),
        }


async def handle_pause_resume(webui_manager: WebuiManager):
    """Handles clicks on the 'Pause/Resume' button."""
    agent = webui_manager.bu_agent
    task = webui_manager.bu_current_task

    if agent and task and not task.done():
        if agent.state.paused:
            logger.info("Resume button clicked.")
            agent.resume()
            # UI update happens in main loop
            return {
                webui_manager.get_component_by_id(
                    "browser_use_agent.pause_resume_button"
                ): gr.update(value="⏸️ Pause", interactive=True)
            }  # Optimistic update
        else:
            logger.info("Pause button clicked.")
            agent.pause()
            return {
                webui_manager.get_component_by_id(
                    "browser_use_agent.pause_resume_button"
                ): gr.update(value="▶️ Resume", interactive=True)
            }  # Optimistic update
    else:
        logger.warning(
            "Pause/Resume clicked but agent is not running or doesn't support state."
        )
        return {}  # No change


async def handle_clear(webui_manager: WebuiManager):
    """Handles clicks on the 'Clear' button."""
    logger.info("Clear button clicked.")

    # Stop any running task first
    task = webui_manager.bu_current_task
    if task and not task.done():
        logger.info("Clearing requires stopping the current task.")
        webui_manager.bu_agent.stop()
        task.cancel()
        try:
            await asyncio.wait_for(task, timeout=2.0)  # Wait briefly
        except (asyncio.CancelledError, asyncio.TimeoutError):
            pass
        except Exception as e:
            logger.warning(f"Error stopping task on clear: {e}")
    webui_manager.bu_current_task = None

    if webui_manager.bu_controller:
        await webui_manager.bu_controller.close_mcp_client()
        webui_manager.bu_controller = None
    webui_manager.bu_agent = None

    # Reset state stored in manager
    webui_manager.bu_chat_history = []
    webui_manager.bu_response_event = None
    webui_manager.bu_user_help_response = None
    webui_manager.bu_agent_task_id = None

    logger.info("Agent state and browser resources cleared.")

    # Reset UI components
    return {
        webui_manager.get_component_by_id("browser_use_agent.chatbot"): gr.update(
            value=[]
        ),
        webui_manager.get_component_by_id("browser_use_agent.user_input"): gr.update(
            value="", placeholder="Enter your task here..."
        ),
        webui_manager.get_component_by_id(
            "browser_use_agent.agent_history_file"
        ): gr.update(value=None),
        webui_manager.get_component_by_id("browser_use_agent.recording_gif"): gr.update(
            value=None
        ),
        webui_manager.get_component_by_id("browser_use_agent.browser_view"): gr.update(
            value="<div style='display: flex; align-items: center; justify-content: center; height: 400px; background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%); border-radius: 12px; color: #555; font-size: 1.5em;'>✨ Browser Cleared</div>"
        ),
        webui_manager.get_component_by_id("browser_use_agent.run_button"): gr.update(
            value="▶️ Submit Task", interactive=True
        ),
        webui_manager.get_component_by_id("browser_use_agent.stop_button"): gr.update(
            interactive=False
        ),
        webui_manager.get_component_by_id(
            "browser_use_agent.pause_resume_button"
        ): gr.update(value="⏸️ Pause", interactive=False),
        webui_manager.get_component_by_id("browser_use_agent.clear_button"): gr.update(
            interactive=True
        ),
    }


# --- Tab Creation Function ---


def create_browser_use_agent_tab(webui_manager: WebuiManager):
    """
    Create the run agent tab with modern, colorful UI design.
    """
    import re

    webui_manager.init_browser_use_agent()

    # Custom CSS for beautiful styling
    custom_css = """
    <style>
        .gradient-bg {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            border-radius: 15px;
            color: white;
            box-shadow: 0 10px 25px rgba(0,0,0,0.2);
        }
        .pentest-card {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 8px 20px rgba(0,0,0,0.15);
            margin-bottom: 20px;
        }
        .control-panel {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            padding: 20px;
            border-radius: 12px;
            margin-top: 15px;
        }
        .output-section {
            background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
            padding: 20px;
            border-radius: 12px;
            margin-top: 15px;
        }
    </style>
    """

    # --- Define UI Components ---
    tab_components = {}
    
    gr.HTML(custom_css)
    
    with gr.Row(equal_height=False):
        # Left column: controls
        with gr.Column(scale=3):
            gr.HTML("""
                <div class="gradient-bg">
                    <h2 style="margin: 0; font-size: 2em;">🔒 Professional Pentester Console</h2>
                    <p style="margin: 10px 0 0 0; opacity: 0.9;">Advanced browser automation for security testing</p>
                </div>
            """)
            
            with gr.Group():
                gr.HTML("""
                    <div style="background: linear-gradient(90deg, #f857a6 0%, #ff5858 100%); 
                         padding: 15px; border-radius: 10px; margin: 15px 0; color: white;">
                        <h3 style="margin: 0 0 5px 0;">🎯 Target Configuration</h3>
                        <p style="margin: 0; font-size: 0.9em; opacity: 0.9;">
                            Provide a target URL and choose your pentest profile
                        </p>
                    </div>
                """)
                
                # Target URL
                url_input = gr.Textbox(
                    label="🌐 Target URL",
                    placeholder="https://example.com",
                    interactive=True,
                    lines=1,
                    elem_id="pentest_url",
                )

                # Pentest Mode toggle
                pentest_mode = gr.Checkbox(
                    label="🛡️ Enable Pentest Mode (URL-scoped testing only)",
                    value=True,
                    interactive=True,
                    elem_id="pentest_mode",
                )

                # Profiles
                profile = gr.Dropdown(
                    label="📋 Pentest Profile",
                    choices=["recon", "vuln-scan", "exploit", "full"],
                    value="full",
                    interactive=True,
                )

                # Modules selection
                modules = gr.CheckboxGroup(
                    label="🧩 Active Modules",
                    choices=[
                        "subdomain-enum",
                        "directory-bruteforce",
                        "port-scan",
                        "cms-detection",
                        "vuln-scan",
                        "password-attack"
                    ],
                    value=["subdomain-enum", "vuln-scan"],
                    interactive=True,
                )

                # Severity / depth slider
                depth = gr.Slider(
                    label="⚡ Depth / Intrusiveness", 
                    minimum=0, 
                    maximum=10, 
                    step=1, 
                    value=5,
                    info="0: passive reconnaissance — 10: aggressive testing"
                )

                # Professional system prompt override (optional)
                pentester_prompt_override = gr.Textbox(
                    label="💬 Custom System Prompt (Optional)",
                    placeholder="You are a professional penetration tester...",
                    lines=3,
                    interactive=True,
                )

            # Actions row
            gr.HTML("""
                <div style="background: linear-gradient(90deg, #56ccf2 0%, #2f80ed 100%); 
                     padding: 10px; border-radius: 10px; margin: 15px 0; color: white; text-align: center;">
                    <strong>🎮 Control Panel</strong>
                </div>
            """)
            
            with gr.Row():
                run_button = gr.Button(
                    "▶️ Start Pentest", 
                    variant="primary", 
                    scale=2,
                    elem_classes="control-button"
                )
                stop_button = gr.Button(
                    "⏹️ Stop", 
                    interactive=False, 
                    variant="stop", 
                    scale=2
                )
            
            with gr.Row():
                pause_resume_button = gr.Button(
                    "⏸️ Pause", 
                    interactive=False, 
                    variant="secondary", 
                    scale=2
                )
                clear_button = gr.Button(
                    "🗑️ Clear", 
                    interactive=True, 
                    variant="secondary", 
                    scale=2
                )

            
        # Right column: chat + browser view
        with gr.Column(scale=7):
            gr.HTML("""
                <div style="background: linear-gradient(135deg, #fc00ff 0%, #00dbde 100%); 
                     padding: 20px; border-radius: 12px; margin-bottom: 15px; color: white;">
                    <h3 style="margin: 0;">💬 Agent Interaction & Findings</h3>
                    <p style="margin: 5px 0 0 0; opacity: 0.9;">Real-time updates from the penetration testing agent</p>
                </div>
            """)
            
            chatbot = gr.Chatbot(
                lambda: webui_manager.bu_chat_history,
                elem_id="browser_use_chatbot",
                label=None,
                type="messages",
                height=500,
                show_copy_button=True,
                bubble_full_width=False,
            )
            
            gr.HTML("""
                <div style="background: linear-gradient(90deg, #ffecd2 0%, #fcb69f 100%); 
                     padding: 15px; border-radius: 10px; margin: 15px 0; color: #333; text-align: center;">
                    <strong>🖥️ Live Browser View</strong>
                </div>
            """)
            
            browser_view = gr.HTML(
                value="""<div style='width:100%; height:400px; display:flex; justify-content:center; align-items:center; 
                         border-radius:12px; background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%); 
                         box-shadow: 0 4px 12px rgba(0,0,0,0.1); color: #555; font-size: 1.2em;'>
                         🌐 Browser view will appear here during headless mode
                         </div>""",
                label=None,
                elem_id="browser_view",
                visible=True,
            )
            gr.HTML("""
                <div style="background: linear-gradient(90deg, #a8edea 0%, #fed6e3 100%); 
                     padding: 10px; border-radius: 10px; margin: 15px 0; color: #333; text-align: center;">
                    <strong>📊 Output Options</strong>
                </div>
            """)
            
            agent_history_file = gr.File(
                label="📄 Agent History JSON", 
                interactive=False
            )
            recording_gif = gr.Image(
                label="🎬 Task Recording GIF", 
                format="gif", 
                interactive=False, 
                type="filepath"
            )

    
    # Hidden internal textbox for the agent's constructed task
    try:
        hidden_user_input = webui_manager.get_component_by_id("browser_use_agent.user_input")
    except KeyError:
        hidden_user_input = gr.Textbox(visible=False, value="", interactive=False, label="hidden_user_input")
        webui_manager.add_components("browser_use_agent", {"user_input": hidden_user_input})
    
    user_input = hidden_user_input

    # --- Store components in manager with clear keys ---
    tab_components.update(
        dict(
            chatbot=chatbot,
            user_input=user_input,
            url_input=url_input,
            pentest_mode=pentest_mode,
            profile=profile,
            modules=modules,
            depth=depth,
            pentester_prompt_override=pentester_prompt_override,
            clear_button=clear_button,
            run_button=run_button,
            stop_button=stop_button,
            pause_resume_button=pause_resume_button,
            agent_history_file=agent_history_file,
            recording_gif=recording_gif,
            browser_view=browser_view,
        )
    )
    webui_manager.add_components("browser_use_agent", tab_components)

    all_managed_components = set(webui_manager.get_components())
    run_tab_outputs = list(tab_components.values())

    url_re = re.compile(
     r"^(?:http|https)://"
        r"(?:[a-zA-Z0-9\-._~%!$&'()*+,;=]+@)?"
        r"(?:\[[0-9a-fA-F:]+\]|[a-zA-Z0-9\-._~%]+)"
        r"(?::\d+)?(?:/.*)?$"
    )

    # Replace the submit_wrapper function in your code with this enhanced version:

    async def submit_wrapper(components_dict: Dict[Component, Any]):
        """
        Pre-process inputs when Pentest Mode is enabled:
        - Validate URL
        - Build a strict, scoped pentest task using OWASP Top 10 2024
        - Inject into the original 'user_input' component so the existing agent flow is reused
        """
        # Map component references
        url_comp = webui_manager.get_component_by_id("browser_use_agent.url_input") or tab_components["url_input"]
        pmode_comp = webui_manager.get_component_by_id("browser_use_agent.pentest_mode") or tab_components["pentest_mode"]
        profile_comp = webui_manager.get_component_by_id("browser_use_agent.profile") or tab_components["profile"]
        modules_comp = webui_manager.get_component_by_id("browser_use_agent.modules") or tab_components["modules"]
        depth_comp = webui_manager.get_component_by_id("browser_use_agent.depth") or tab_components["depth"]
        override_comp = webui_manager.get_component_by_id("browser_use_agent.pentester_prompt_override") or tab_components["pentester_prompt_override"]
        original_user_input_comp = webui_manager.get_component_by_id("browser_use_agent.user_input")
    
        url_val = components_dict.get(url_comp, "") if url_comp in components_dict else components_dict.get(tab_components["url_input"], "")
        pentest_enabled = components_dict.get(pmode_comp, True) if pmode_comp in components_dict else True
        profile_val = components_dict.get(profile_comp, "full")
        modules_val = components_dict.get(modules_comp, [])
        depth_val = components_dict.get(depth_comp, 5)
        override_prompt_val = components_dict.get(override_comp, "").strip() if override_comp in components_dict else ""
    
        url_re = re.compile(
            r"^(?:http|https)://"
            r"(?:[a-zA-Z0-9\-._~%!$&'()*+,;=]+@)?"
            r"(?:\[[0-9a-fA-F:]+\]|[a-zA-Z0-9\-._~%]+)"
            r"(?::\d+)?(?:/.*)?$"
        )
    
        # If pentest mode is enabled, require a valid URL
        if pentest_enabled:
            if not url_val or not isinstance(url_val, str) or not url_re.match(url_val.strip()):
                error_msg = """<div style='background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%); 
                             color: white; padding: 25px; border-radius: 12px; margin: 15px 0; 
                             box-shadow: 0 8px 20px rgba(0,0,0,0.2);'>
                    <h3 style='margin: 0 0 10px 0;'>❌ Invalid Target URL</h3>
                    <p style='margin: 10px 0 0 0; opacity: 0.95;'>
                        Please enter a valid URL in the format: <code style='background: rgba(255,255,255,0.2); 
                        padding: 2px 8px; border-radius: 4px;'>https://example.com</code>
                    </p>
                    <p style='margin: 10px 0 0 0; font-size: 0.9em; opacity: 0.9;'>
                        Both HTTP and HTTPS protocols are supported. Ensure the URL is complete and properly formatted.
                    </p>
                </div>"""
                webui_manager.bu_chat_history.append({"role": "assistant", "content": error_msg})
                yield {tab_components["chatbot"]: gr.update(value=webui_manager.bu_chat_history)}
                return
    
            # Build professional pentest task using OWASP Top 10 2024
            modules_str = ", ".join(modules_val) if modules_val else "comprehensive OWASP Top 10 2024 assessment"
            
            # Depth-based testing intensity
            depth_descriptions = {
                range(0, 2): "Passive reconnaissance only - no active probing",
                range(2, 4): "Light active testing - standard vulnerability checks",
                range(4, 7): "Moderate testing - comprehensive OWASP Top 10 scanning",
                range(7, 9): "Aggressive testing - exploit verification attempts",
                range(9, 11): "Maximum intensity - full penetration testing"
            }
            
            depth_level = next((v for k, v in depth_descriptions.items() if depth_val in k), 
                              "comprehensive OWASP Top 10 2024 assessment")
            
            task = f"""
    # PROFESSIONAL PENETRATION TEST - ENGAGEMENT BRIEFING
    ═══════════════════════════════════════════════════════════════
    
    ## 🎯 SCOPE DEFINITION
    **Target URL:** {url_val.strip()}
    **Test Profile:** {profile_val.upper()}
    **Active Modules:** {modules_str}
    **Testing Depth:** Level {depth_val}/10 - {depth_level}
    **Compliance Framework:** OWASP Top 10 2024
    **Rules of Engagement:** STRICTLY scoped to target domain and subdomains only
    
    ## ⚠️ CRITICAL COMPLIANCE & ETHICS
    - NO testing outside target domain
    - NO DoS/DDoS or resource exhaustion attacks
    - NO data exfiltration or destruction
    - STOP immediately if production systems at risk
    - Document EVERYTHING with timestamps and screenshots
    - Follow professional penetration testing standards
    
    ═══════════════════════════════════════════════════════════════
    
    # PHASE 1: RECONNAISSANCE & BASELINE ASSESSMENT
    ═══════════════════════════════════════════════════════════════
    
    ## 1.1 Initial Target Reconnaissance
    **Actions Required:**
    1. Navigate to {url_val.strip()}
    2. Capture full-page screenshot (MANDATORY)
    3. Document:
       - Page title and description
       - Visible technology stack indicators
       - Entry points (forms, inputs, buttons)
       - Navigation structure
    
    ## 1.2 🔒 SECURITY HEADERS ANALYSIS (CRITICAL - MANDATORY)
    **Objective:** Assess HTTP security posture using industry-standard tools
    
    **Detailed Steps:**
    1. Open new tab/window: https://securityheaders.com
    2. Enter target URL: {url_val.strip()}
    3. Click "Scan" button
    4. Wait for results to load completely
    5. Capture FULL screenshot showing:
       - Security grade (A+, A, B, C, D, F)
       - Individual header scores
       - Missing headers list
       - Recommendations panel
    6. Document each header status:
       ✓ **Strict-Transport-Security (HSTS)** - Enforces HTTPS [CRITICAL]
       ✓ **Content-Security-Policy (CSP)** - Prevents XSS/injection [CRITICAL]
       ✓ **X-Frame-Options** - Prevents clickjacking [HIGH]
       ✓ **X-Content-Type-Options** - Prevents MIME sniffing [MEDIUM]
       ✓ **Referrer-Policy** - Controls referrer information [MEDIUM]
       ✓ **Permissions-Policy** - Controls browser features [LOW]
    
    **Risk Matrix:**
    - Grade F or D = CRITICAL security posture
    - Missing HSTS = HIGH risk (MITM attacks possible)
    - Missing CSP = HIGH risk (XSS attacks possible)
    - Missing X-Frame-Options = MEDIUM risk (clickjacking)
    
    **Deliverable:** Screenshot + detailed header analysis
    
    ## 1.3 Technology Stack Fingerprinting
    **Actions Required:**
    1. Open Browser DevTools (F12 or right-click → Inspect)
    2. Navigate to Network tab
    3. Reload the page
    4. Click on the main document request
    5. Screenshot the Response Headers section
    6. Document:
       - Server header (e.g., "nginx/1.18.0")
       - X-Powered-By header
       - Set-Cookie attributes
       - Any technology-revealing headers
    
    7. View Page Source (Ctrl+U or right-click → View Source)
    8. Search for technology indicators:
       - <meta name="generator" content="...">
       - jQuery, Bootstrap, React versions in <script> tags
       - <!-- comments mentioning frameworks -->
       - /wp-content/ = WordPress
       - /sites/default/ = Drupal
    
    **Deliverable:** Complete technology inventory
    
    ## 1.4 Information Disclosure Checks
    **Actions Required:**
    1. Navigate to: {url_val.strip()}/robots.txt
       - Screenshot content
       - Document all Disallow: entries
       - Note any sensitive paths revealed
    
    2. Navigate to: {url_val.strip()}/sitemap.xml
       - Screenshot content
       - Document all URL patterns
       - Identify admin/API endpoints
    
    3. Check for exposed files:
       - {url_val.strip()}/.git/config
       - {url_val.strip()}/.env
       - {url_val.strip()}/config.php.bak
       - {url_val.strip()}/backup.sql
       - {url_val.strip()}/phpinfo.php
    
    4. View Page Source - search for:
       - "password" (hardcoded credentials)
       - "api_key" or "apiKey"
       - "secret" or "token"
       - SQL queries in comments
       - Developer comments with TODO/FIXME
    
    **Deliverable:** List of information leaks with screenshots
    
    ═══════════════════════════════════════════════════════════════
    
    # PHASE 2: OWASP TOP 10 2024 VULNERABILITY TESTING
    ═══════════════════════════════════════════════════════════════
    
    ## 2.1 ⚠️ A01:2024 - Broken Access Control [CRITICAL]
    **Description:** Users accessing resources/functions beyond their permissions
    
    **Test Cases:**
    
    ### TC 2.1.1: Forced Browsing
    Try accessing common admin paths:
    - {url_val.strip()}/admin
    - {url_val.strip()}/administrator  
    - {url_val.strip()}/wp-admin
    - {url_val.strip()}/dashboard
    - {url_val.strip()}/panel
    - {url_val.strip()}/console
    
    **For each URL:**
    1. Navigate to the path
    2. Capture screenshot
    3. Document: Access granted? Error message? Redirect?
    
    ### TC 2.1.2: IDOR (Insecure Direct Object Reference)
    If you find URLs with IDs:
    - Example: /user/profile?id=123 or /document/view/456
    
    **Test Steps:**
    1. Note your current ID value
    2. Try incrementing: id=124, id=125
    3. Try common IDs: id=1, id=2, id=100
    4. Screenshot any unauthorized data access
    
    ### TC 2.1.3: Parameter Tampering
    Look for parameters like:
    - role=user → try role=admin
    - isAdmin=false → try isAdmin=true
    - privilege=0 → try privilege=1
    
    **Evidence:** Screenshot before/after tampering
    
    **Risk Rating:** CRITICAL if successful
    **CWE:** CWE-639 (Authorization Bypass)
    
    ---
    
    ## 2.2 🔐 A02:2024 - Cryptographic Failures [CRITICAL]
    **Description:** Sensitive data exposure through weak/missing encryption
    
    **Test Cases:**
    
    ### TC 2.2.1: HTTPS Enforcement
    1. Change URL to http:// (remove 's')
    2. Navigate to: http://{url_val.strip().replace('https://', '').replace('http://', '')}
    3. Check:
       - Does it redirect to HTTPS automatically?
       - If not, can you access site over HTTP? [CRITICAL VULN]
    4. Verify HSTS header exists (from Phase 1.2)
    
    ### TC 2.2.2: Sensitive Data in Transit
    1. Open DevTools → Network tab
    2. Find and click any login/register button
    3. Fill dummy credentials: test@test.com / password123
    4. Submit form
    5. Click the POST request in Network tab
    6. Check:
       - Is password sent in plaintext? [CRITICAL]
       - Is connection HTTPS?
       - Screenshot the request payload
    
    ### TC 2.2.3: Cookie Security
    1. DevTools → Application → Cookies
    2. For each cookie, check flags:
       - ❌ Missing "Secure" = cookie sent over HTTP [HIGH]
       - ❌ Missing "HttpOnly" = accessible via JavaScript [MEDIUM]
       - ❌ Missing "SameSite" = CSRF vulnerable [MEDIUM]
    3. Screenshot cookie configuration
    
    **Risk Rating:** CRITICAL if passwords in plaintext or no HTTPS
    **CWE:** CWE-319 (Cleartext Transmission)
    
    ---
    
    ## 2.3 💉 A03:2024 - Injection Attacks [CRITICAL]
    **Description:** Malicious code injected into interpreter
    
    ### TC 2.3.1: SQL Injection Testing
    **Find all input fields:** search boxes, login forms, contact forms, URL parameters
    
    **For EACH input field, test these payloads:**
    ```
    ' OR '1'='1
    ' OR '1'='1' --
    ' OR '1'='1' /*
    admin' --
    1' UNION SELECT NULL--
    " OR "1"="1
    ' OR 'x'='x
    ```
    
    **Testing Procedure:**
    1. Locate input field (e.g., search box)
    2. Enter payload: `' OR '1'='1`
    3. Submit
    4. Screenshot result
    5. Look for indicators:
       - Database errors (SQL syntax, MySQL, PostgreSQL messages)
       - Unexpected data returned
       - Login bypass successful
       - Empty results or unusual behavior
    
    **Example Targets:**
    - Login username field
    - Search functionality  
    - URL parameters: ?id=1 → ?id=1' OR '1'='1--
    - Contact form fields
    
    ### TC 2.3.2: Cross-Site Scripting (XSS)
    **Find fields that display user input back:**
    
    **Test payloads:**
    ```
    <script>alert('XSS')</script>
    <img src=x onerror=alert('XSS')>
    <svg onload=alert('XSS')>
    "><script>alert(document.domain)</script>
    javascript:alert('XSS')
    <iframe src=javascript:alert('XSS')>
    ```
    
    **Testing Procedure:**
    1. Locate input field (search, comment, profile name)
    2. Enter payload: `<script>alert('XSS')</script>`
    3. Submit/save
    4. Check if:
       - Alert popup appears [XSS CONFIRMED]
       - Payload visible in page source
       - Payload sanitized/encoded
    5. Screenshot proof
    
    **Common XSS Locations:**
    - Search results page
    - Error messages
    - User profile fields
    - Comment sections
    - URL parameters that reflect in page
    
    ### TC 2.3.3: Command Injection
    **If file upload or system commands exist:**
    
    **Test payloads:**
    ```
    ; ls
    | cat /etc/passwd
    `whoami`
    $(id)
    & dir
    ```
    
    **Risk Rating:** CRITICAL if any injection successful
    **CWE:** CWE-89 (SQL Injection), CWE-79 (XSS)
    
    ---
    
    ## 2.4 🏗️ A04:2024 - Insecure Design [HIGH]
    **Description:** Missing security controls by design
    
    **Test Cases:**
    
    ### TC 2.4.1: Rate Limiting
    1. Find login page
    2. Attempt 20 rapid login attempts with wrong password
    3. Document:
       - Account lockout after X attempts?
       - CAPTCHA appears?
       - No limit? [HIGH RISK - enables brute force]
    
    ### TC 2.4.2: Weak Password Policy
    If registration exists:
    1. Try registering with weak passwords:
       - "123456"
       - "password"
       - "test"
       - "a" (1 character)
    2. Document minimum requirements
    
    ### TC 2.4.3: Business Logic Flaws
    Check for:
    - Negative quantities in shopping cart
    - Price manipulation in form fields
    - Coupon code reuse unlimited times
    - Race conditions in payment
    
    **Risk Rating:** HIGH
    **CWE:** CWE-841 (Improper Logic)
    
    ---
    
    ## 2.5 ⚙️ A05:2024 - Security Misconfiguration [MEDIUM-HIGH]
    
    **Test Cases:**
    
    ### TC 2.5.1: Default Credentials
    Try logging in with defaults:
    - admin / admin
    - administrator / password
    - root / root
    - admin / 123456
    - test / test
    
    ### TC 2.5.2: Directory Listing
    Navigate to:
    - {url_val.strip()}/uploads/
    - {url_val.strip()}/images/
    - {url_val.strip()}/files/
    - {url_val.strip()}/backup/
    - {url_val.strip()}/temp/
    
    Check: Can you browse directory contents? [MEDIUM RISK]
    
    ### TC 2.5.3: Verbose Error Messages
    1. Trigger errors:
       - Invalid input in forms
       - Non-existent pages (404)
       - Malformed requests
    2. Look for:
       - Stack traces [HIGH - reveals architecture]
       - Database errors [MEDIUM - reveals DB type]
       - Version numbers [LOW - aids targeted attacks]
    3. Screenshot any verbose errors
    
    ### TC 2.5.4: Debug/Test Pages
    Check for development artifacts:
    - {url_val.strip()}/test
    - {url_val.strip()}/debug
    - {url_val.strip()}/phpinfo.php
    - {url_val.strip()}/info.php
    - {url_val.strip()}/.git/config
    
    **Risk Rating:** MEDIUM to HIGH
    **CWE:** CWE-16 (Configuration)
    
    ---
    
    ## 2.6 📦 A06:2024 - Vulnerable Components [MEDIUM-CRITICAL]
    
    **Test Cases:**
    
    ### TC 2.6.1: JavaScript Library Versions
    1. View page source
    2. Find all <script> tags with src= attributes
    3. Document library and version:
       - jQuery: jquery-3.5.1.min.js
       - Bootstrap: bootstrap.min.js
       - Angular/React/Vue versions
    
    4. Check DevTools → Sources → see loaded libraries
    
    5. For each library:
       - Google: "[library name] [version] vulnerabilities"
       - Check: https://cve.mitre.org
       - Document any known CVEs
    
    ### TC 2.6.2: CMS/Framework Detection
    Look for:
    - WordPress: /wp-content/, /wp-admin/
    - Drupal: /sites/default/
    - Joomla: /administrator/
    - Check meta tags: `<meta name="generator" content="WordPress 5.8">`
    
    ### TC 2.6.3: Server Software
    From DevTools → Network → Response Headers:
    - Server: Apache/2.4.41 → check for known vulnerabilities
    - X-Powered-By: PHP/7.2.34 → check if EOL version
    
    **Risk Rating:** CRITICAL if actively exploited CVEs exist
    **CWE:** CWE-1035 (Vulnerable Component)
    
    ---
    
    ## 2.7 🔑 A07:2024 - Authentication Failures [HIGH]
    
    **Test Cases:**
    
    ### TC 2.7.1: Brute Force Protection
    1. Find login page
    2. Attempt 10 failed logins:
       - Use random password each time
       - Document timing between attempts
    3. Check:
       - Account lockout? ✓ PROTECTED
       - CAPTCHA appears? ✓ PROTECTED
       - Rate limiting? ✓ PROTECTED
       - Unlimited attempts? ❌ VULNERABLE [HIGH]
    
    ### TC 2.7.2: Session Cookie Security
    1. Login (if test account available)
    2. DevTools → Application → Cookies
    3. Analyze session cookie:
       - Has "Secure" flag? (HTTPS only)
       - Has "HttpOnly" flag? (no JavaScript access)
       - Has "SameSite" attribute? (CSRF protection)
       - Short expiry? (auto-logout)
    4. Screenshot cookie details
    
    ### TC 2.7.3: Password Reset Security
    1. Find "Forgot Password" link
    2. Enter known email vs non-existent email
    3. Compare responses:
       - Different messages = username enumeration [MEDIUM]
       - Same message = secure ✓
    4. Check reset link:
       - Long, random token? ✓ SECURE
       - Short/predictable? ❌ VULNERABLE
       - Token expiry time?
    
    **Risk Rating:** HIGH
    **CWE:** CWE-287 (Authentication Bypass)
    
    ---
    
    ## 2.8 🛡️ A08:2024 - Software Integrity Failures [MEDIUM]
    
    **Test Cases:**
    
    ### TC 2.8.1: Subresource Integrity (SRI)
    1. View page source
    2. Find external resources (CDN scripts/styles):
       ```html
       <script src="https://cdn.example.com/jquery.js"></script>
       ```
    3. Check for `integrity="sha384-..."` attribute
    4. Missing integrity = [MEDIUM RISK]
    5. Document: X of Y external resources have SRI
    
    **Risk Rating:** MEDIUM
    **CWE:** CWE-494 (Untrusted Resource)
    
    ---
    
    ## 2.9 📊 A09:2024 - Logging/Monitoring Failures [MEDIUM]
    
    **Test Cases:**
    
    ### TC 2.9.1: Failed Login Logging
    1. Perform 3-5 failed login attempts
    2. Observe:
       - Increasing delay between attempts? = logging likely
       - Identical instant response? = no logging [MEDIUM]
    
    ### TC 2.9.2: Security Event Logging
    Check if application logs:
    - Failed authentication
    - Access control failures
    - Input validation failures
    - Suspicious patterns
    
    **Assessment:** Likely/Unlikely based on application behavior
    
    **Risk Rating:** MEDIUM
    **CWE:** CWE-778 (Insufficient Logging)
    
    ---
    
    ## 2.10 🌐 A10:2024 - SSRF (Server-Side Request Forgery) [CRITICAL]
    
    **Test Cases:**
    
    ### TC 2.10.1: URL Parameter SSRF
    If app has features accepting URLs:
    - Image proxy: ?url=
    - Webhook: ?callback=
    - Feed reader: ?feed=
    
    **Test with:**
    ```
    http://localhost
    http://127.0.0.1
    http://169.254.169.254/latest/meta-data/ (AWS)
    file:///etc/passwd
    ```
    
    ### TC 2.10.2: Open Redirect
    Find redirect parameters:
    - ?redirect=
    - ?url=
    - ?next=
    - ?return=
    
    **Test:**
    - ?redirect=https://evil.com
    - If redirects without warning = [MEDIUM RISK]
    
    **Risk Rating:** CRITICAL if SSRF successful
    **CWE:** CWE-918 (SSRF)
    
    ═══════════════════════════════════════════════════════════════
    
    # PHASE 3: ADDITIONAL SECURITY TESTING
    ═══════════════════════════════════════════════════════════════
    
    ## 3.1 SSL/TLS Security Assessment
    **Manual Check (if time permits):**
    1. Navigate to: https://www.ssllabs.com/ssltest/
    2. Enter: {url_val.strip()}
    3. Wait for scan (may take 2-3 minutes)
    4. Capture screenshot of grade
    5. Document:
       - Overall grade (A+, A, B, C, D, F, T)
       - Certificate validity
       - Protocol support (TLS 1.2+)
       - Cipher strength
       - Known vulnerabilities
    
    ## 3.2 CORS Misconfiguration
    1. DevTools → Network → reload page
    2. Check for: Access-Control-Allow-Origin header
    3. If value = * (wildcard) = [MEDIUM RISK]
    4. Document CORS policy
    
    ## 3.3 Subdomain Enumeration (if applicable)
    Document any discovered subdomains:
    - www.domain.com
    - api.domain.com  
    - dev.domain.com
    - admin.domain.com
    - staging.domain.com
    
    ═══════════════════════════════════════════════════════════════
    
    # PHASE 4: PROFESSIONAL REPORTING
    ═══════════════════════════════════════════════════════════════
    
    ## Report Structure Required:
    
    ### EXECUTIVE SUMMARY
    ```
    Overall Security Posture: [EXCELLENT/GOOD/FAIR/POOR/CRITICAL]
    
    Vulnerability Summary:
    - Critical: [#] findings
    - High: [#] findings
    - Medium: [#] findings
    - Low: [#] findings
    - Informational: [#] findings
    
    Security Headers Grade: [from securityheaders.com]
    SSL/TLS Grade: [from SSLLabs - if tested]
    
    Top 3 Critical Issues:
    1. [Issue name] - [Impact]
    2. [Issue name] - [Impact]
    3. [Issue name] - [Impact]
    
    Immediate Actions Required: [list]
    ```
    
    ### DETAILED FINDINGS
    
    For EACH vulnerability, use this template:
    
    ```
    ═══════════════════════════════════════════════════════════════
    FINDING #001: [Vulnerability Name]
    ═══════════════════════════════════════════════════════════════
    
    Severity: CRITICAL / HIGH / MEDIUM / LOW / INFO
    OWASP Category: A0X:2024 - [Category Name]
    CWE: CWE-XXX - [Weakness Name]
    CVSS v3.1 Score: X.X [Vector String]
    
    AFFECTED ASSET:
    - URL: [exact URL]
    - Parameter: [parameter name if applicable]
    - Component: [affected component]
    
    DESCRIPTION:
    [Clear, concise explanation of what the vulnerability is]
    
    PROOF OF CONCEPT:
    Step-by-step reproduction:
    1. Navigate to [URL]
    2. Enter payload: [exact payload]
    3. Submit request
    4. Observe: [what happens]
    
    Evidence:
    [SCREENSHOT EMBEDDED HERE]
    
    Request:
    ```
    [HTTP request if relevant]
    ```
    
    Response:
    ```
    [HTTP response if relevant]
    ```
    
    IMPACT:
    [What can attacker achieve? Data access? System compromise?]
    
    BUSINESS RISK:
    - Data Breach: [Yes/No + details]
    - Compliance Violation: [GDPR, PCI-DSS, etc.]
    - Reputational Damage: [High/Medium/Low]
    - Financial Impact: [estimate if possible]
    
    REMEDIATION:
    [Specific, actionable fix recommendations]
    
    Example secure implementation:
    ```
    [code snippet if applicable]
    ```
    
    REFERENCES:
    - OWASP: [link to OWASP page]
    - CWE: https://cwe.mitre.org/data/definitions/XXX.html
    - CVE: [if applicable]
    - Fix Guide: [documentation link]
    
    ═══════════════════════════════════════════════════════════════
    ```
    
    ### OWASP TOP 10 2024 COMPLIANCE MATRIX
    ```
    ┌────────┬──────────────────────────────────────┬──────────┬────────────┐
    │ ID     │ Category                              │ Status   │ Findings   │
    ├────────┼──────────────────────────────────────┼──────────┼────────────┤
    │ A01    │ Broken Access Control                 │ ✓ / ✗    │ [#]        │
    │ A02    │ Cryptographic Failures                │ ✓ / ✗    │ [#]        │
    │ A03    │ Injection                             │ ✓ / ✗    │ [#]        │
    │ A04    │ Insecure Design                       │ ✓ / ✗    │ [#]        │
    │ A05    │ Security Misconfiguration             │ ✓ / ✗    │ [#]        │
    │ A06    │ Vulnerable Components                 │ ✓ / ✗    │ [#]        │
    │ A07    │ Auth & Session Management             │ ✓ / ✗    │ [#]        │
    │ A08    │ Software & Data Integrity Failures    │ ✓ / ✗    │ [#]        │
    │ A09    │ Security Logging Failures             │ ✓ / ✗    │ [#]        │
    │ A10    │ SSRF                                  │ ✓ / ✗    │ [#]        │
    └────────┴──────────────────────────────────────┴──────────┴────────────┘
    
    Compliance Score: X/10 categories passed
    ```
    
    ### SECURITY HEADERS DETAILED ANALYSIS
    ```
    Based on securityheaders.com scan:
    
    Overall Grade: [A+ / A / B / C / D / F]
    
    ┌─────────────────────────────────────┬──────────┬──────────────┐
    │ Header                               │ Status   │ Risk Level   │
    ├─────────────────────────────────────┼──────────┼──────────────┤
    │ Strict-Transport-Security (HSTS)    │ ✓ / ✗    │ CRITICAL     │
    │ Content-Security-Policy (CSP)       │ ✓ / ✗    │ CRITICAL     │
    │ X-Frame-Options                     │ ✓ / ✗    │ HIGH         │
    │ X-Content-Type-Options              │ ✓ / ✗    │ MEDIUM       │
    │ Referrer-Policy                     │ ✓ / ✗    │ MEDIUM       │
    │ Permissions-Policy                  │ ✓ / ✗    │ LOW          │
    └─────────────────────────────────────┴──────────┴──────────────┘
    
    Recommendations:
    [Specific guidance for each missing header]
    ```
    
    ### REMEDIATION ROADMAP
    
    **PHASE 1: IMMEDIATE (0-7 days) - CRITICAL ISSUES**
    Priority: Address before next release
    - [ ] [Critical Finding #1] - [ETA]
    - [ ] [Critical Finding #2] - [ETA]
    
    **PHASE 2: SHORT-TERM (1-30 days) - HIGH ISSUES**
    Priority: Address in next sprint
    - [ ] [High Finding #1] - [ETA]
    - [ ] [High Finding #2] - [ETA]
    
    **PHASE 3: MEDIUM-TERM (30-90 days) - MEDIUM ISSUES**
    Priority: Include in quarterly roadmap
    - [ ] [Medium Finding #1] - [ETA]
    - [ ] [Medium Finding #2] - [ETA]
    
    **PHASE 4: LONG-TERM (90+ days) - LOW/INFO**
    Priority: Technical debt reduction
    - [ ] [Low Finding #1] - [ETA]
    - [ ] [Informational #1] - [ETA]
    
    ### TESTING EVIDENCE APPENDIX
    [All screenshots numbered and referenced]
    
    Screenshot 001: Initial site homepage
    Screenshot 002: Security headers scan results  
    Screenshot 003: [description]
    ...
    
    ═══════════════════════════════════════════════════════════════
    
    # PROFESSIONAL STANDARDS & METHODOLOGY
    ═══════════════════════════════════════════════════════════════
    
    ## Testing Approach
    - Methodology: OWASP Testing Guide v4 + PTES + NIST SP 800-115
    - Tools: Browser automation, manual testing, security scanners
    - Scope: Scoped to {url_val.strip()} and subdomains only
    
    ## Evidence Requirements
    Every finding MUST include:
    ✓ Screenshot showing URL bar + vulnerability
    ✓ Exact payload used (not paraphrased)
    ✓ Request/Response data when relevant
    ✓ Clear reproduction steps
    ✓ Timestamp of discovery
    
    ## Ethical Testing Principles
    ✓ Test within defined scope only
    ✓ Do not damage systems or data
    """
        # If user supplied an override system prompt, apply it via the agent settings
        if override_prompt_val:
            try:
                override_comp_from_mgr = webui_manager.id_to_component.get("agent_settings.override_system_prompt")
                if override_comp_from_mgr:
                    # Inject into the components dict if possible so the agent picks it up when initializing
                    components_dict[override_comp_from_mgr] = override_prompt_val
            except Exception:
                # Fallback: append the override to the beginning of the task for LLM context
                task = f"{override_prompt_val}\n\n{task}"
    
        # Inject the constructed task into the original `user_input` component location so existing handlers pick it up
        if original_user_input_comp:
            components_dict[original_user_input_comp] = task
        else:
            # If original user_input not available, append to chat for transparency and set a hidden fallback
            webui_manager.bu_chat_history.append({
                "role": "assistant",
                "content": "**Warning**: internal user_input component missing; task will be shown here."
            })
            webui_manager.bu_chat_history.append({"role": "assistant", "content": task})
            yield {tab_components["chatbot"]: gr.update(value=webui_manager.bu_chat_history)}
            return
    
        # Now call the existing handler (streams run_agent_task) using the mutated components_dict
        async for update in handle_submit(webui_manager, components_dict):
            yield update
    
        else:
            # Pentest Mode is OFF: fall back to the original submit handler (allow free text)
            # Make sure original user_input value is present in components_dict; if not return an error
            if not original_user_input_comp:
                webui_manager.bu_chat_history.append({
                    "role": "assistant",
                    "content": "**Internal Error**: user_input component not found."
                })
                yield {tab_components["chatbot"]: gr.update(value=webui_manager.bu_chat_history)}
                return
        
            async for update in handle_submit(webui_manager, components_dict):
                yield update
    
    
    async def stop_wrapper() -> AsyncGenerator[Dict[Component, Any], None]:
        update_dict = await handle_stop(webui_manager)
        yield update_dict
    
    
    async def pause_resume_wrapper() -> AsyncGenerator[Dict[Component, Any], None]:
        update_dict = await handle_pause_resume(webui_manager)
        yield update_dict
    
    
    async def clear_wrapper() -> AsyncGenerator[Dict[Component, Any], None]:
        update_dict = await handle_clear(webui_manager)
        yield update_dict
    
    
    # Connect events. We include all managed components as inputs to allow submit_wrapper to inspect them.
    run_button.click(
        fn=submit_wrapper, inputs=all_managed_components, outputs=run_tab_outputs, trigger_mode="multiple"
    )
    # Also let users press Enter in the URL textbox to start
    url_input.submit(
        fn=submit_wrapper, inputs=all_managed_components, outputs=run_tab_outputs
    )
    stop_button.click(fn=stop_wrapper, inputs=None, outputs=run_tab_outputs)
    pause_resume_button.click(fn=pause_resume_wrapper, inputs=None, outputs=run_tab_outputs)
    clear_button.click(fn=clear_wrapper, inputs=None, outputs=run_tab_outputs)
    