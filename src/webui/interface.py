import gradio as gr

from src.webui.webui_manager import WebuiManager
from src.webui.components.agent_settings_tab import create_agent_settings_tab
from src.webui.components.browser_settings_tab import create_browser_settings_tab
from src.webui.components.browser_use_agent_tab import create_browser_use_agent_tab
from src.webui.components.deep_research_agent_tab import create_deep_research_agent_tab
from src.webui.components.load_save_config_tab import create_load_save_config_tab

theme_map = {
    "Default": gr.themes.Default(),
    "Soft": gr.themes.Soft(),
    "Monochrome": gr.themes.Monochrome(),
    "Glass": gr.themes.Glass(),
    "Origin": gr.themes.Origin(),
    "Citrus": gr.themes.Citrus(),
    "Ocean": gr.themes.Ocean(),
    "Base": gr.themes.Base()
}


def create_ui(theme_name="Ocean"):
    css = """
    /* Global Container Styling */
    .gradio-container {
        width: 85vw !important; 
        max-width: 85% !important; 
        margin-left: auto !important;
        margin-right: auto !important;
        padding-top: 20px !important;
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%) !important;
        min-height: 100vh;
    }
    
    /* Animated Gradient Background */
    body {
        background: linear-gradient(-45deg, #0f0c29, #302b63, #24243e, #1a1a2e);
        background-size: 400% 400%;
        animation: gradientShift 15s ease infinite;
    }
    
    @keyframes gradientShift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    /* Header Styling with Cyber Theme */
    .header-text {
        text-align: center;
        margin-bottom: 30px;
        padding: 40px 20px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 20px;
        box-shadow: 0 15px 35px rgba(102, 126, 234, 0.4),
                    0 5px 15px rgba(0, 0, 0, 0.3),
                    inset 0 0 30px rgba(255, 255, 255, 0.1);
        position: relative;
        overflow-x: hidden;
        overflow-y: hidden;
        border: 2px solid rgba(255, 255, 255, 0.1);
    }
    
    .header-text::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: linear-gradient(45deg, transparent, rgba(255, 255, 255, 0.1), transparent);
        animation: shine 3s infinite;
    }
    
    @keyframes shine {
        0% { transform: translateX(-100%) translateY(-100%) rotate(45deg); }
        100% { transform: translateX(100%) translateY(100%) rotate(45deg); }
    }
    
    .header-text h1 {
        background: linear-gradient(90deg, #00f2fe 0%, #4facfe 25%, #00f2fe 50%, #4facfe 75%, #00f2fe 100%);
        background-size: 200% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        animation: textShine 3s linear infinite;
        font-size: 3.5em;
        font-weight: 900;
        margin: 0;
        text-shadow: 0 0 30px rgba(0, 242, 254, 0.5);
        letter-spacing: 3px;
    }
    
    @keyframes textShine {
        to { background-position: 200% center; }
    }
    
    .header-text h3 {
        color: #fff;
        margin-top: 15px;
        font-size: 1.3em;
        font-weight: 500;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
        opacity: 0.95;
    }
    
    /* Tab Styling */
    .tabs {
        background: rgba(255, 255, 255, 0.05) !important;
        backdrop-filter: blur(10px);
        border-radius: 15px !important;
        padding: 10px !important;
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    .tab-nav {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        border-radius: 12px !important;
        padding: 5px !important;
        gap: 8px !important;
    }
    
    .tab-nav button {
        background: rgba(255, 255, 255, 0.1) !important;
        color: white !important;
        border: 2px solid transparent !important;
        border-radius: 10px !important;
        padding: 12px 24px !important;
        font-weight: 600 !important;
        transition: all 0.3s ease !important;
        font-size: 1.05em !important;
        backdrop-filter: blur(5px);
    }
    
    .tab-nav button:hover {
        background: rgba(255, 255, 255, 0.2) !important;
        border-color: rgba(255, 255, 255, 0.3) !important;
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
    }
    
    .tab-nav button.selected {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%) !important;
        border-color: rgba(255, 255, 255, 0.5) !important;
        box-shadow: 0 8px 20px rgba(245, 87, 108, 0.4),
                    inset 0 0 20px rgba(255, 255, 255, 0.2);
        transform: scale(1.05);
    }
    
    /* Tab Content Styling */
    .tab-header-text {
        text-align: center;
        background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
        padding: 25px;
        border-radius: 15px;
        margin-bottom: 25px;
        box-shadow: 0 8px 20px rgba(67, 233, 123, 0.3);
        border: 2px solid rgba(255, 255, 255, 0.2);
    }
    
    .tab-header-text h3 {
        color: white;
        font-size: 1.8em;
        margin: 0;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
        font-weight: 700;
    }
    
    /* Form Elements Styling */
    .block {
        background: rgba(255, 255, 255, 0.05) !important;
        backdrop-filter: blur(10px);
        border-radius: 15px !important;
        padding: 20px !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.2);
        margin-bottom: 20px !important;
    }
    
    label {
        color: #fff !important;
        font-weight: 600 !important;
        font-size: 1.05em !important;
        text-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
    }
    
    input, textarea, select {
        background: rgba(255, 255, 255, 0.1) !important;
        border: 2px solid rgba(255, 255, 255, 0.2) !important;
        color: white !important;
        border-radius: 10px !important;
        padding: 12px !important;
        transition: all 0.3s ease !important;
    }
    
    input:focus, textarea:focus, select:focus {
        background: rgba(255, 255, 255, 0.15) !important;
        border-color: #4facfe !important;
        box-shadow: 0 0 20px rgba(79, 172, 254, 0.4) !important;
        outline: none !important;
    }
    
    /* Button Styling */
    .primary {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        border: none !important;
        color: white !important;
        padding: 14px 28px !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        font-size: 1.1em !important;
        cursor: pointer !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
    }
    
    .primary:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 30px rgba(102, 126, 234, 0.6);
    }
    
    .secondary {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%) !important;
        border: none !important;
        color: white !important;
        padding: 14px 28px !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        font-size: 1.1em !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 6px 20px rgba(245, 87, 108, 0.4);
    }
    
    .secondary:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 30px rgba(245, 87, 108, 0.6);
    }
    
    .stop {
        background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%) !important;
        border: none !important;
        color: white !important;
        padding: 14px 28px !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        font-size: 1.1em !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 6px 20px rgba(255, 107, 107, 0.4);
    }
    
    .stop:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 30px rgba(255, 107, 107, 0.6);
    }
    
    /* Card/Panel Styling */
    .theme-section {
        margin-bottom: 20px;
        padding: 25px;
        border-radius: 15px;
        background: linear-gradient(135deg, rgba(67, 233, 123, 0.1) 0%, rgba(56, 249, 215, 0.1) 100%);
        border: 2px solid rgba(67, 233, 123, 0.3);
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.2);
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
    }
    
    .theme-section:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 35px rgba(67, 233, 123, 0.4);
        border-color: rgba(67, 233, 123, 0.5);
    }
    
    /* Scrollbar Styling */
    ::-webkit-scrollbar {
        width: 12px;
    }
    
    ::-webkit-scrollbar-track {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
        border: 2px solid rgba(255, 255, 255, 0.1);
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(135deg, #764ba2 0%, #667eea 100%);
    }
    
    /* Chatbot/Message Styling */
    .message {
        background: rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        padding: 15px !important;
        margin: 10px 0 !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    }
    
    .message.user {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    }
    
    .message.bot {
        background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%) !important;
    }
    
    /* Glow Effects */
    .glow-blue {
        box-shadow: 0 0 20px rgba(79, 172, 254, 0.6),
                    0 0 40px rgba(79, 172, 254, 0.4),
                    0 0 60px rgba(79, 172, 254, 0.2);
    }
    
    .glow-purple {
        box-shadow: 0 0 20px rgba(118, 75, 162, 0.6),
                    0 0 40px rgba(118, 75, 162, 0.4),
                    0 0 60px rgba(118, 75, 162, 0.2);
    }
    
    .glow-green {
        box-shadow: 0 0 20px rgba(67, 233, 123, 0.6),
                    0 0 40px rgba(67, 233, 123, 0.4),
                    0 0 60px rgba(67, 233, 123, 0.2);
    }
    
    /* Floating Animation for Icons */
    @keyframes float {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-10px); }
    }
    
    .floating {
        animation: float 3s ease-in-out infinite;
    }
    
    /* Cyber Grid Background Effect */
    .cyber-grid {
        background-image: 
            linear-gradient(rgba(79, 172, 254, 0.1) 1px, transparent 1px),
            linear-gradient(90deg, rgba(79, 172, 254, 0.1) 1px, transparent 1px);
        background-size: 50px 50px;
    }
    
    /* Neon Text Effect */
    .neon-text {
        color: #fff;
        text-shadow: 
            0 0 10px rgba(79, 172, 254, 0.8),
            0 0 20px rgba(79, 172, 254, 0.6),
            0 0 30px rgba(79, 172, 254, 0.4),
            0 0 40px rgba(118, 75, 162, 0.8),
            0 0 70px rgba(118, 75, 162, 0.6),
            0 0 80px rgba(118, 75, 162, 0.4);
    }
    
    /* Pulse Animation */
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.6; }
    }
    
    .pulse {
        animation: pulse 2s ease-in-out infinite;
    }
    
    /* Info/Warning/Success Boxes */
    .info-box {
        background: linear-gradient(135deg, rgba(79, 172, 254, 0.2) 0%, rgba(0, 242, 254, 0.2) 100%);
        border-left: 4px solid #4facfe;
        padding: 20px;
        border-radius: 10px;
        margin: 15px 0;
        color: #fff;
        box-shadow: 0 4px 15px rgba(79, 172, 254, 0.3);
    }
    
    .warning-box {
        background: linear-gradient(135deg, rgba(255, 193, 7, 0.2) 0%, rgba(255, 152, 0, 0.2) 100%);
        border-left: 4px solid #ffc107;
        padding: 20px;
        border-radius: 10px;
        margin: 15px 0;
        color: #fff;
        box-shadow: 0 4px 15px rgba(255, 193, 7, 0.3);
    }
    
    .success-box {
        background: linear-gradient(135deg, rgba(67, 233, 123, 0.2) 0%, rgba(56, 249, 215, 0.2) 100%);
        border-left: 4px solid #43e97b;
        padding: 20px;
        border-radius: 10px;
        margin: 15px 0;
        color: #fff;
        box-shadow: 0 4px 15px rgba(67, 233, 123, 0.3);
    }
    
    /* Responsive Design */
    @media (max-width: 1200px) {
        .gradio-container {
            width: 95vw !important;
            max-width: 95% !important;
        }
        
        .header-text h1 {
            font-size: 2.5em;
        }
    }
    
    @media (max-width: 768px) {
        .header-text h1 {
            font-size: 2em;
        }
        
        .header-text h3 {
            font-size: 1.1em;
        }
        
        .tab-nav button {
            padding: 10px 16px !important;
            font-size: 0.95em !important;
        }
    }
    """

    # Dark mode with enhanced cyber effects
    js_func = """
    function refresh() {
        const url = new URL(window.location);

        if (url.searchParams.get('__theme') !== 'dark') {
            url.searchParams.set('__theme', 'dark');
            window.location.href = url.href;
        }
        
        // Add cyber grid effect to body
        document.body.classList.add('cyber-grid');
        
        // Add floating animation to emojis in tabs
        setTimeout(() => {
            const tabButtons = document.querySelectorAll('.tab-nav button');
            tabButtons.forEach(button => {
                if (button.textContent.match(/[⚙️🌐🤖🎁📁]/)) {
                    button.classList.add('floating');
                }
            });
        }, 100);
    }
    """

    ui_manager = WebuiManager()

    with gr.Blocks(
            title="WEBHAWK - AI Powered Browser Agent", 
            theme=theme_map[theme_name], 
            css=css, 
            js=js_func,
    ) as demo:
        with gr.Row():
            gr.HTML(
                """
                <div class="header-text" style="overflow-x: hidden; overflow-y: hidden;">
                    <h1 class="neon-text">🦅 WEBHAWK</h1>
                    <h3>AI Powered Autonomous Browser Agent</h3>
                    <p style="font-size: 1.1em; margin-top: 10px; opacity: 0.9;">
                        Learn Security by Doing, Not Just Reading
                    </p>
                </div>
                """,
                elem_classes=["header-text"],
            )

        with gr.Tabs() as tabs:
            with gr.TabItem("⚙️ Agent Settings"):
                gr.HTML(
                    """
                    <div class="info-box">
                        <h3 style="margin-top: 0;">⚙️ Configure Your AI Agent</h3>
                        <p>Customize LLM models, system prompts, and agent behavior parameters.</p>
                    </div>
                    """
                )
                create_agent_settings_tab(ui_manager)

            with gr.TabItem("🌐 Browser Settings"):
                gr.HTML(
                    """
                    <div class="info-box">
                        <h3 style="margin-top: 0;">🌐 Browser Configuration</h3>
                        <p>Set up browser automation parameters, headless mode, and recording options.</p>
                    </div>
                    """
                )
                create_browser_settings_tab(ui_manager)

            with gr.TabItem("🤖 Run Agent"):
                gr.HTML(
                    """
                    <div class="success-box">
                        <h3 style="margin-top: 0;">🤖 Execute Your Mission</h3>
                        <p>Deploy your AI agent to perform automated browser tasks and penetration testing.</p>
                    </div>
                    """
                )
                create_browser_use_agent_tab(ui_manager)

            with gr.TabItem("🎁 Agent Marketplace"):
                gr.HTML(
                    """
                    <div class="tab-header-text glow-green">
                        <h3>🎁 Specialized Agent Templates</h3>
                        <p style="color: white; margin: 10px 0 0 0; opacity: 0.95;">
                            Pre-built agents optimized for specific security tasks
                        </p>
                    </div>
                    """
                )
                with gr.Tabs():
                    with gr.TabItem("🔍 Deep Research"):
                        gr.HTML(
                            """
                            <div class="success-box">
                                <h3 style="margin-top: 0;">🔍 Deep Research Agent</h3>
                                <p>Advanced reconnaissance and intelligence gathering capabilities.</p>
                            </div>
                            """
                        )
                        create_deep_research_agent_tab(ui_manager)

            with gr.TabItem("📁 Load & Save Config"):
                gr.HTML(
                    """
                    <div class="warning-box">
                        <h3 style="margin-top: 0;">📁 Configuration Management</h3>
                        <p>Save and load your agent configurations for quick deployment.</p>
                    </div>
                    """
                )
                create_load_save_config_tab(ui_manager)

    return demo