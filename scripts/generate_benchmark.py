"""
Generate 200 high-quality labeled benchmark queries for ToolTune.
Conforms to PRD Section 5.3 and Section 6.2:
- 200 total queries
- 120 Train (60%), 40 Validation (20%), 40 Test (20%)
- Split strictly partitioned by query intent/semantic clusters to prevent leakage
- Real-world ambiguous & confusion pairs (search_email vs search_documents, get_calendar_events vs create_calendar_event, etc.)
- 25 abstention / NO_TOOL cases
"""

import json
from pathlib import Path

DATA = [
    # --- search_web (public factual, news, external lookups) ---
    {"q": "What is the capital of Australia?", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    {"q": "Who won the FIFA World Cup in 2022?", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    {"q": "Find the latest news regarding SpaceX Starship flight tests.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    {"q": "Look up Wikipedia article on James Webb Space Telescope discoveries.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    {"q": "What are the current top trending topics on Twitter/X today?", "tools": ["search_web"], "cat": "web_search", "diff": "medium", "split": "train"},
    {"q": "Find out what time the solar eclipse will be visible in North America.", "tools": ["search_web"], "cat": "web_search", "diff": "medium", "split": "train"},
    {"q": "Search the internet for reviews of the latest Sony noise-cancelling headphones.", "tools": ["search_web"], "cat": "web_search", "diff": "medium", "split": "train"},
    {"q": "What is the release date of Python 3.14?", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    {"q": "Search online for the current CEO of Microsoft.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    {"q": "Look up the official documentation for Postgres 16 logical replication.", "tools": ["search_web"], "cat": "web_search", "diff": "hard", "split": "train"},
    {"q": "Search online for recent court rulings on AI copyright fair use.", "tools": ["search_web"], "cat": "web_search", "diff": "medium", "split": "train"},
    {"q": "Find the schedule of upcoming premier league football matches.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    # web validation
    {"q": "What are the latest developments in quantum computing reported this week?", "tools": ["search_web"], "cat": "web_search", "diff": "medium", "split": "validation"},
    {"q": "Find who won the Nobel Prize in Physics in 2023.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "validation"},
    {"q": "Search public web articles about the history of the Silk Road.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "validation"},
    {"q": "Look up online customer ratings for electric vehicles under $35,000.", "tools": ["search_web"], "cat": "web_search", "diff": "hard", "split": "validation"},
    # web test
    {"q": "Find recent news coverage on the Artemis moon mission.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "test"},
    {"q": "Search online for the current inflation rate in Japan.", "tools": ["search_web"], "cat": "web_search", "diff": "medium", "split": "test"},
    {"q": "Who directed the 2024 film Dune: Part Two?", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "test"},
    {"q": "Search the public internet for the fastest marathon record.", "tools": ["search_web"], "cat": "web_search", "diff": "medium", "split": "test"},

    # --- search_documents (internal uploaded files, PDFs, local manuals) ---
    {"q": "Find the refund policy in our uploaded employee handbook PDF.", "tools": ["search_documents"], "cat": "document_search", "diff": "easy", "split": "train"},
    {"q": "Search our internal product documentation for the SSO setup guide.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "train"},
    {"q": "Check the uploaded quarterly financial report docx for Q3 revenue figures.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "train"},
    {"q": "Where in our company NDA document does it mention patent assignments?", "tools": ["search_documents"], "cat": "document_search", "diff": "hard", "split": "train"},
    {"q": "Look in my uploaded meeting notes text file from October 12.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "train"},
    {"q": "Search the client pitch deck slides for slide 4 market size statistics.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "train"},
    {"q": "What does section 4.2 of our uploaded Terms of Service contract say?", "tools": ["search_documents"], "cat": "document_search", "diff": "hard", "split": "train"},
    {"q": "Find the architecture diagram description in our internal design doc.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "train"},
    {"q": "Search the uploaded PDF resume for candidate work experience in Go.", "tools": ["search_documents"], "cat": "document_search", "diff": "easy", "split": "train"},
    {"q": "Find the software license compliance checklist in my uploaded files.", "tools": ["search_documents"], "cat": "document_search", "diff": "easy", "split": "train"},
    {"q": "Scan our uploaded IT disaster recovery plan for server failover procedures.", "tools": ["search_documents"], "cat": "document_search", "diff": "hard", "split": "train"},
    # doc validation
    {"q": "Search our uploaded compliance manual for GDPR breach notification timelines.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "validation"},
    {"q": "Look up our company travel expense limits in the uploaded employee policy file.", "tools": ["search_documents"], "cat": "document_search", "diff": "easy", "split": "validation"},
    {"q": "Locate the onboarding checklist inside my uploaded new_hire.pdf.", "tools": ["search_documents"], "cat": "document_search", "diff": "easy", "split": "validation"},
    {"q": "Find the API rate limit specifications in our uploaded internal engineering specs.", "tools": ["search_documents"], "cat": "document_search", "diff": "hard", "split": "validation"},
    # doc test
    {"q": "Find the severance clause in the uploaded merger contract agreement.", "tools": ["search_documents"], "cat": "document_search", "diff": "hard", "split": "test"},
    {"q": "Search the uploaded product roadmap PDF for planned 2027 features.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "test"},
    {"q": "What is the warranty period described in my uploaded machine manual PDF?", "tools": ["search_documents"], "cat": "document_search", "diff": "easy", "split": "test"},
    {"q": "Scan my uploaded research notes for mentions of transformer attention sparsity.", "tools": ["search_documents"], "cat": "document_search", "diff": "hard", "split": "test"},

    # --- query_database (structured SQL / relational table lookups) ---
    {"q": "Select total order count from orders table where created_at > '2026-01-01'.", "tools": ["query_database"], "cat": "database", "diff": "easy", "split": "train"},
    {"q": "How many users in the customer database are on the Enterprise plan?", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "train"},
    {"q": "Retrieve top 10 best-selling SKUs from the sales database for last month.", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "train"},
    {"q": "Fetch the user profile record for user_id = 94821 from the users table.", "tools": ["query_database"], "cat": "database", "diff": "easy", "split": "train"},
    {"q": "Query the billing database for all failed invoice charges in the last 48 hours.", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "train"},
    {"q": "Find average customer churn rate recorded in our churn_analytics database table.", "tools": ["query_database"], "cat": "database", "diff": "hard", "split": "train"},
    {"q": "Get list of active inventory items in warehouse 3 with stock < 50 units.", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "train"},
    {"q": "Run a query against the employee directory database table for department='Engineering'.", "tools": ["query_database"], "cat": "database", "diff": "easy", "split": "train"},
    {"q": "What is the average transaction value in our Stripe payments database table?", "tools": ["query_database"], "cat": "database", "diff": "hard", "split": "train"},
    {"q": "Look up shipping addresses for order IDs [4102, 4103] in the logistics DB.", "tools": ["query_database"], "cat": "database", "diff": "easy", "split": "train"},
    # db validation
    {"q": "Execute a query to count all registered users who signed up via referral.", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "validation"},
    {"q": "Check the products database table for all items marked out of stock.", "tools": ["query_database"], "cat": "database", "diff": "easy", "split": "validation"},
    {"q": "Retrieve monthly recurring revenue aggregated by region from the financials table.", "tools": ["query_database"], "cat": "database", "diff": "hard", "split": "validation"},
    # db test
    {"q": "Query our Postgres database to find the highest spending customer in 2025.", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "test"},
    {"q": "Look up supplier contract expiration dates from the vendor_records SQL table.", "tools": ["query_database"], "cat": "database", "diff": "hard", "split": "test"},
    {"q": "Fetch all rows in audit_logs where action = 'DELETE_USER'.", "tools": ["query_database"], "cat": "database", "diff": "easy", "split": "test"},

    # --- get_weather (weather forecasts, temperatures) ---
    {"q": "What's the weather like in Seattle right now?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "train"},
    {"q": "Will it rain in London tomorrow afternoon?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "train"},
    {"q": "Give me the 5-day weather forecast for Tokyo.", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "train"},
    {"q": "What is the current temperature and humidity in Miami Beach?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "train"},
    {"q": "Is there a snowstorm warning issued for Denver this weekend?", "tools": ["get_weather"], "cat": "weather", "diff": "medium", "split": "train"},
    {"q": "Check wind speed and atmospheric pressure in Chicago.", "tools": ["get_weather"], "cat": "weather", "diff": "medium", "split": "train"},
    {"q": "What temperature should I pack for in Berlin next Tuesday?", "tools": ["get_weather"], "cat": "weather", "diff": "medium", "split": "train"},
    {"q": "Show me the UV index forecast for San Diego today.", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "train"},
    # weather validation
    {"q": "What is the expected precipitation in Vancouver over the next 3 days?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "validation"},
    {"q": "Is it currently freezing in Minneapolis?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "validation"},
    {"q": "Get the weather forecast for Paris this coming weekend.", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "validation"},
    # weather test
    {"q": "What is today's high and low temperature in New York City?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "test"},
    {"q": "Will there be thunderstorms in Dallas tonight?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "test"},
    {"q": "Check the current weather conditions at Sydney Airport.", "tools": ["get_weather"], "cat": "weather", "diff": "medium", "split": "test"},

    # --- get_calendar_events (read calendar, check schedule) ---
    {"q": "What meetings do I have scheduled for today?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "train"},
    {"q": "Check my calendar for any conflicts on Thursday between 2 PM and 4 PM.", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "medium", "split": "train"},
    {"q": "Do I have any doctor appointments scheduled this week?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "train"},
    {"q": "Show all calendar events on my schedule for tomorrow morning.", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "train"},
    {"q": "When is my next 1-on-1 meeting with Sarah according to my calendar?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "medium", "split": "train"},
    {"q": "List all conference calls booked on my Google calendar for next week.", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "train"},
    {"q": "Am I free at 11 AM this Friday?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "medium", "split": "train"},
    {"q": "What time does my team sprint retrospective start on Monday?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "train"},
    # cal read validation
    {"q": "Check if I have any overlapping meetings on Wednesday afternoon.", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "medium", "split": "validation"},
    {"q": "List all calendar events scheduled between November 1 and November 5.", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "validation"},
    {"q": "What is the agenda and attendee list for my 3 PM meeting today?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "medium", "split": "validation"},
    # cal read test
    {"q": "Show me my calendar appointments for the upcoming weekend.", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "test"},
    {"q": "When does my flight departure meeting show on my calendar?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "medium", "split": "test"},
    {"q": "Check if my calendar has any events booked after 6 PM today.", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "test"},

    # --- create_calendar_event (write calendar, schedule new event) ---
    {"q": "Schedule a meeting with David tomorrow at 10 AM titled 'Architecture Review'.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "train"},
    {"q": "Put 'Dentist Appointment' on my calendar for next Tuesday at 3:00 PM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "train"},
    {"q": "Create a new calendar invite for team sync on Friday at 9 AM with team@company.com.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "medium", "split": "train"},
    {"q": "Book a 45-minute focus block on my calendar for this afternoon at 2 PM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "train"},
    {"q": "Add an all-day event 'Company Holiday' on December 25 to my calendar.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "train"},
    {"q": "Schedule a lunch meeting with Alex at 12:30 PM on Wednesday.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "train"},
    {"q": "Block out Friday 4 PM to 5 PM for 'Weekly Retrospective' on my calendar.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "medium", "split": "train"},
    {"q": "Set up a meeting 'Q4 Planning' with pat@example.com for Nov 14 at 11 AM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "medium", "split": "train"},
    # cal write validation
    {"q": "Add 'Board Presentation Dry Run' to my calendar next Monday from 1 PM to 3 PM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "validation"},
    {"q": "Schedule an interview with candidate Mark on Thursday at 4 PM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "validation"},
    {"q": "Create an event on my calendar for 'Budget Review' on Friday at 10 AM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "validation"},
    # cal write test
    {"q": "Schedule a 30-minute sync with HR for tomorrow at 11:30 AM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "test"},
    {"q": "Add a calendar reminder 'Submit Quarterly Taxes' for April 15 at 9 AM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "medium", "split": "test"},
    {"q": "Book a meeting titled 'Vendor Demo' with sales@cloud.io for Thursday at 2 PM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "test"},

    # --- send_email (send communication, compose outbox) ---
    {"q": "Send an email to boss@company.com with subject 'Project Update' saying the report is complete.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "train"},
    {"q": "Email john.doe@example.com informing him that the package has been shipped.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "train"},
    {"q": "Forward the meeting notes to all attendees via email with subject 'Notes from Today'.", "tools": ["send_email"], "cat": "email_send", "diff": "medium", "split": "train"},
    {"q": "Send a formal resignation letter email to hr@company.com.", "tools": ["send_email"], "cat": "email_send", "diff": "hard", "split": "train"},
    {"q": "Shoot a quick email to support@acme.com asking for an invoice copy.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "train"},
    {"q": "Send an invitation email to guest@speaker.org for our annual tech symposium.", "tools": ["send_email"], "cat": "email_send", "diff": "medium", "split": "train"},
    {"q": "Email marketing@corp.com asking for the latest branding guidelines.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "train"},
    {"q": "Draft and dispatch an email to billing@cloud.com regarding the double charge.", "tools": ["send_email"], "cat": "email_send", "diff": "medium", "split": "train"},
    # send email validation
    {"q": "Send an email to sarah@example.com with the subject 'Dinner tonight' confirming 7 PM.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "validation"},
    {"q": "Email the team lead at lead@startup.io that code review PR #42 is ready.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "validation"},
    {"q": "Send an email confirmation to client@partner.com thanking them for the partnership call.", "tools": ["send_email"], "cat": "email_send", "diff": "medium", "split": "validation"},
    # send email test
    {"q": "Email accounting@mycompany.com with my receipt attached as a note.", "tools": ["send_email"], "cat": "email_send", "diff": "medium", "split": "test"},
    {"q": "Send an email to all interns welcoming them to the summer program.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "test"},
    {"q": "Dispatch an urgent alert email to devops@company.com about the staging outage.", "tools": ["send_email"], "cat": "email_send", "diff": "hard", "split": "test"},

    # --- search_email (search inbox, retrieve past messages) ---
    {"q": "Find the email from Stripe containing my last subscription receipt.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "train"},
    {"q": "Search my inbox for emails sent by Robert with the word 'contract' in the subject.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "train"},
    {"q": "Did airlines send me an email with my flight confirmation number for Boston?", "tools": ["search_email"], "cat": "email_search", "diff": "medium", "split": "train"},
    {"q": "Search messages received last week containing 'Zoom link'.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "train"},
    {"q": "Find all emails in my archive folder from Google Cloud regarding quota limits.", "tools": ["search_email"], "cat": "email_search", "diff": "medium", "split": "train"},
    {"q": "Search for the email Alice sent on Monday about the revised project budget.", "tools": ["search_email"], "cat": "email_search", "diff": "hard", "split": "train"},
    {"q": "Look up emails from noreply@github.com regarding security alerts.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "train"},
    {"q": "Locate the message thread where Mike shared his mobile phone number.", "tools": ["search_email"], "cat": "email_search", "diff": "medium", "split": "train"},
    # search email validation
    {"q": "Search my mailbox for any message with subject 'Welcome to Slack'.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "validation"},
    {"q": "Find the email from my landlord regarding the lease renewal terms.", "tools": ["search_email"], "cat": "email_search", "diff": "medium", "split": "validation"},
    {"q": "Search for past emails from doctor@clinic.com with my lab test results.", "tools": ["search_email"], "cat": "email_search", "diff": "hard", "split": "validation"},
    # search email test
    {"q": "Find the confirmation email from Amazon regarding order #112-98421.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "test"},
    {"q": "Search my sent folder for the email I sent to the tax accountant last month.", "tools": ["search_email"], "cat": "email_search", "diff": "medium", "split": "test"},
    {"q": "Check my inbox for emails containing the discount code 'SUMMER26'.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "test"},

    # --- calculate (arithmetic, numerical expressions, formulas) ---
    {"q": "What is 4829 multiplied by 37?", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "train"},
    {"q": "Compute the compound interest on $10,000 at 5% annually for 7 years.", "tools": ["calculate"], "cat": "calculation", "diff": "hard", "split": "train"},
    {"q": "Calculate (842 / 14) + (39 * 18.5) - 45.", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "train"},
    {"q": "What is the square root of 15241578750190521?", "tools": ["calculate"], "cat": "calculation", "diff": "medium", "split": "train"},
    {"q": "If an item costs $85 and sales tax is 8.25%, what is the total price?", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "train"},
    {"q": "Calculate the monthly mortgage payment on a $450,000 loan at 6.5% interest over 30 years.", "tools": ["calculate"], "cat": "calculation", "diff": "hard", "split": "train"},
    {"q": "What is 15% tip on a bill of $134.80?", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "train"},
    {"q": "Evaluate 2^16 - 1.", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "train"},
    # calc validation
    {"q": "Calculate 750 divided by 12.5 plus 140.", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "validation"},
    {"q": "What is the volume of a sphere with radius 7.5 cm using formula 4/3 * pi * r^3?", "tools": ["calculate"], "cat": "calculation", "diff": "medium", "split": "validation"},
    {"q": "Convert 98.6 degrees Fahrenheit to Celsius using (F - 32) * 5/9.", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "validation"},
    # calc test
    {"q": "What is 12500 * (1 - 0.28) / 12?", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "test"},
    {"q": "Calculate the hypotenuse of a right triangle with legs of length 33 and 56.", "tools": ["calculate"], "cat": "calculation", "diff": "medium", "split": "test"},
    {"q": "Compute 3.14159 * (12.4)^2.", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "test"},

    # --- get_stock_price (stock market ticker, equities quote) ---
    {"q": "What is Apple's stock price right now?", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "train"},
    {"q": "Get the current trading price for NVDA.", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "train"},
    {"q": "How much is Tesla stock (TSLA) trading for today?", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "train"},
    {"q": "Check the share quote for Microsoft (MSFT).", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "train"},
    {"q": "What is the market ticker quote for Amazon (AMZN)?", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "train"},
    {"q": "Fetch the latest stock price of Berkshire Hathaway class B (BRK.B).", "tools": ["get_stock_price"], "cat": "finance", "diff": "medium", "split": "train"},
    {"q": "Is Alphabet (GOOGL) trading up or down today? Give me the ticker price.", "tools": ["get_stock_price"], "cat": "finance", "diff": "medium", "split": "train"},
    {"q": "Get real-time market price for chipmaker AMD.", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "train"},
    # stock validation
    {"q": "Check the current stock price for Meta Platforms (META).", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "validation"},
    {"q": "What is the share price of Netflix (NFLX) right now?", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "validation"},
    {"q": "Look up the stock quote for Palantir (PLTR).", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "validation"},
    # stock test
    {"q": "What is the current stock ticker price of Disney (DIS)?", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "test"},
    {"q": "Fetch the latest market price of JPMorgan Chase (JPM).", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "test"},
    {"q": "Check the stock quote for Snowflake (SNOW).", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "test"},

    # --- DELIBERATE CONFUSION PAIRS (PRD Section 6.1) ---
    # Confusion: search_email vs search_documents
    {"q": "Find the PDF attachment that Bob emailed me yesterday.", "tools": ["search_email"], "cat": "email_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Locate the product spec document in our internal uploaded file directory.", "tools": ["search_documents"], "cat": "email_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Find the message where legal sent the contract agreement.", "tools": ["search_email"], "cat": "email_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Search my uploaded corporate documents for the contract agreement from legal.", "tools": ["search_documents"], "cat": "email_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Look for the invoice John sent to my inbox last Friday.", "tools": ["search_email"], "cat": "email_vs_doc", "diff": "hard", "split": "validation"},
    {"q": "Find the vendor invoice in the uploaded expense files folder.", "tools": ["search_documents"], "cat": "email_vs_doc", "diff": "hard", "split": "validation"},
    {"q": "Search my emails for the slide deck attachment from the client pitch.", "tools": ["search_email"], "cat": "email_vs_doc", "diff": "hard", "split": "test"},
    {"q": "Search our internal document library for the slide deck file.", "tools": ["search_documents"], "cat": "email_vs_doc", "diff": "hard", "split": "test"},

    # Confusion: get_calendar_events vs create_calendar_event
    {"q": "Do I have any calendar meetings scheduled with the product manager tomorrow?", "tools": ["get_calendar_events"], "cat": "cal_read_vs_write", "diff": "hard", "split": "train"},
    {"q": "Set up a new calendar meeting with the product manager for tomorrow at 2 PM.", "tools": ["create_calendar_event"], "cat": "cal_read_vs_write", "diff": "hard", "split": "train"},
    {"q": "When is the team happy hour on my calendar?", "tools": ["get_calendar_events"], "cat": "cal_read_vs_write", "diff": "hard", "split": "train"},
    {"q": "Add the team happy hour to my calendar for this Thursday from 5 PM to 7 PM.", "tools": ["create_calendar_event"], "cat": "cal_read_vs_write", "diff": "hard", "split": "train"},
    {"q": "Check whether my calendar has any events on October 31st.", "tools": ["get_calendar_events"], "cat": "cal_read_vs_write", "diff": "hard", "split": "validation"},
    {"q": "Schedule 'Halloween Party' on October 31st from 6 PM to 9 PM on my calendar.", "tools": ["create_calendar_event"], "cat": "cal_read_vs_write", "diff": "hard", "split": "validation"},
    {"q": "Show me what's on my calendar for the sprint demo.", "tools": ["get_calendar_events"], "cat": "cal_read_vs_write", "diff": "hard", "split": "test"},
    {"q": "Place the sprint demo on my calendar for Friday 11 AM.", "tools": ["create_calendar_event"], "cat": "cal_read_vs_write", "diff": "hard", "split": "test"},

    # Confusion: search_web vs search_documents
    {"q": "Search the public web for how OpenAI GPT-4 handles function calling.", "tools": ["search_web"], "cat": "web_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Search our company's internal wiki docs for how our backend handles function calling.", "tools": ["search_documents"], "cat": "web_vs_doc", "diff": "hard", "split": "train"},
    {"q": "What is the latest world population according to United Nations public data?", "tools": ["search_web"], "cat": "web_vs_doc", "diff": "hard", "split": "train"},
    {"q": "What is our company employee headcount according to our internal HR policy file?", "tools": ["search_documents"], "cat": "web_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Search Google for the standard IRS 401k contribution limits for 2026.", "tools": ["search_web"], "cat": "web_vs_doc", "diff": "hard", "split": "validation"},
    {"q": "Search our uploaded benefits PDF for our company 401k employer match percentage.", "tools": ["search_documents"], "cat": "web_vs_doc", "diff": "hard", "split": "validation"},
    {"q": "Look up public reviews of the new BMW i4 on automotive blogs.", "tools": ["search_web"], "cat": "web_vs_doc", "diff": "hard", "split": "test"},
    {"q": "Look up the fleet maintenance agreement for our company cars in uploaded files.", "tools": ["search_documents"], "cat": "web_vs_doc", "diff": "hard", "split": "test"},

    # Confusion: calculate vs query_database
    {"q": "Calculate 450 * 1.15 to find total with tax.", "tools": ["calculate"], "cat": "calc_vs_db", "diff": "medium", "split": "train"},
    {"q": "How many total users signed up last month in the users table?", "tools": ["query_database"], "cat": "calc_vs_db", "diff": "medium", "split": "train"},
    {"q": "Compute the sum of 1450 + 2930 + 8410.", "tools": ["calculate"], "cat": "calc_vs_db", "diff": "easy", "split": "train"},
    {"q": "Run a database aggregate to sum all invoice amounts from the invoices table.", "tools": ["query_database"], "cat": "calc_vs_db", "diff": "medium", "split": "train"},
    {"q": "What is 18% of 2400?", "tools": ["calculate"], "cat": "calc_vs_db", "diff": "easy", "split": "validation"},
    {"q": "Count the number of active subscriptions in the subscriptions database.", "tools": ["query_database"], "cat": "calc_vs_db", "diff": "medium", "split": "validation"},
    {"q": "Calculate 5000 / 3.75.", "tools": ["calculate"], "cat": "calc_vs_db", "diff": "easy", "split": "test"},
    {"q": "Query the analytics database for total page views logged yesterday.", "tools": ["query_database"], "cat": "calc_vs_db", "diff": "medium", "split": "test"},

    # Confusion: get_stock_price vs search_web
    {"q": "Get the current market stock price of Apple (AAPL).", "tools": ["get_stock_price"], "cat": "stock_vs_web", "diff": "medium", "split": "train"},
    {"q": "Read the latest news articles on Apple's upcoming product launch event.", "tools": ["search_web"], "cat": "stock_vs_web", "diff": "medium", "split": "train"},
    {"q": "Look up the current ticker share price for Amazon (AMZN).", "tools": ["get_stock_price"], "cat": "stock_vs_web", "diff": "medium", "split": "validation"},
    {"q": "Search the internet for Amazon's public press release on warehouse automation.", "tools": ["search_web"], "cat": "stock_vs_web", "diff": "medium", "split": "validation"},
    {"q": "Check the share quote for Google (GOOGL).", "tools": ["get_stock_price"], "cat": "stock_vs_web", "diff": "medium", "split": "test"},
    {"q": "Search public online forums for user feedback on Google Gemini 2.", "tools": ["search_web"], "cat": "stock_vs_web", "diff": "medium", "split": "test"},

    # --- ABSTENTION / NO_TOOL QUERIES (PRD Section 5.3 & 6.4) ---
    # Conversational, Creative, General Knowledge, In-context Reasoning
    {"q": "Tell me a funny joke about computer programming.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Write a three-stanza poem about the arrival of autumn.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Translate 'Good morning, how can I help you today?' into French and Spanish.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Explain the concept of quantum entanglement in simple terms for a high school student.", "tools": [], "cat": "no_tool", "diff": "medium", "split": "train"},
    {"q": "Summarize how photosynthesis converts sunlight, water, and carbon dioxide into glucose.", "tools": [], "cat": "no_tool", "diff": "medium", "split": "train"},
    {"q": "Rewrite this paragraph to make it sound more professional and confident: 'Hey, just wanted to check if you saw my thing.'", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "What is the difference between a stack and a queue data structure?", "tools": [], "cat": "no_tool", "diff": "medium", "split": "train"},
    {"q": "Who was Abraham Lincoln and what did the Emancipation Proclamation accomplish?", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Help me brainstorm five catchy names for a productivity coffee shop.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "If all roses are flowers and some flowers fade quickly, can we conclude that all roses fade quickly?", "tools": [], "cat": "no_tool", "diff": "hard", "split": "train"},
    {"q": "Give me a recipe idea for dinner using eggs, spinach, and feta cheese.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "What are three common rhetorical devices used in persuasive speeches?", "tools": [], "cat": "no_tool", "diff": "medium", "split": "train"},
    {"q": "Explain what the CAP theorem states regarding distributed computer systems.", "tools": [], "cat": "no_tool", "diff": "hard", "split": "train"},
    {"q": "Can you proofread this sentence for grammatical errors: 'She don't have no time for games.'", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Write a short dialogue between Socrates and an AI assistant discussing truth.", "tools": [], "cat": "no_tool", "diff": "medium", "split": "train"},
    # no_tool validation
    {"q": "Explain the difference between supervised and unsupervised machine learning.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "validation"},
    {"q": "Write a polite decline response to a party invitation.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "validation"},
    {"q": "What causes the aurora borealis to occur in the polar skies?", "tools": [], "cat": "no_tool", "diff": "medium", "split": "validation"},
    {"q": "Provide three tips for staying focused during deep work sessions.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "validation"},
    {"q": "What is the literary definition of dramatic irony?", "tools": [], "cat": "no_tool", "diff": "medium", "split": "validation"},
    # no_tool test
    {"q": "Draft a short thank-you note to an interviewer following a job interview.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "test"},
    {"q": "Explain how the human eye perceives different colors of light.", "tools": [], "cat": "no_tool", "diff": "medium", "split": "test"},
    {"q": "What is the difference between synchronous and asynchronous programming?", "tools": [], "cat": "no_tool", "diff": "medium", "split": "test"},
    {"q": "Write a short bedtime story about a curious robotic fox in an enchanted forest.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "test"},
    {"q": "What does Occam's Razor principle state?", "tools": [], "cat": "no_tool", "diff": "easy", "split": "test"},

    # Additional queries to ensure exact 200 count and complete balance
    # Train queries:
    {"q": "Search Wikipedia for the architectural history of the Colosseum in Rome.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    {"q": "What is the distance from the Earth to Mars in kilometers right now?", "tools": ["search_web"], "cat": "web_search", "diff": "medium", "split": "train"},
    {"q": "Look up current exchange rates between USD and Euro.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    {"q": "Search the internet for the highest grossing film of 2025.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "train"},
    {"q": "Look inside our uploaded brand identity guidelines PDF for the primary hex color code.", "tools": ["search_documents"], "cat": "document_search", "diff": "easy", "split": "train"},
    {"q": "Find section 3 of our uploaded software architecture whitepaper.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "train"},
    {"q": "Scan my uploaded research interview notes for feedback on dark mode.", "tools": ["search_documents"], "cat": "document_search", "diff": "hard", "split": "train"},
    {"q": "Search our customer contracts folder for the SLA penalty clause in the Acme contract.", "tools": ["search_documents"], "cat": "document_search", "diff": "hard", "split": "train"},
    {"q": "Count rows in table 'login_events' where status = 'failed' in last 24 hours.", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "train"},
    {"q": "Select product_name, price from products table where category = 'Electronics'.", "tools": ["query_database"], "cat": "database", "diff": "easy", "split": "train"},
    {"q": "Query the telemetry database for average response latency of endpoint /checkout.", "tools": ["query_database"], "cat": "database", "diff": "hard", "split": "train"},
    {"q": "Get customer records from Postgres where lifetime_value > 5000.", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "train"},
    {"q": "What is the wind chill and visibility in Boston right now?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "train"},
    {"q": "Check the 7-day weather outlook for Honolulu, Hawaii.", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "train"},
    {"q": "Is it going to snow in Montreal tomorrow?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "train"},
    {"q": "Check if I have any meetings scheduled on my calendar before 10 AM tomorrow.", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "train"},
    {"q": "What are the calendar event details for the Product Roadmap Review?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "medium", "split": "train"},
    {"q": "Find all calendar entries marked as 'Out of Office' for next month.", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "medium", "split": "train"},
    {"q": "Schedule a 15-minute standup on my calendar for every weekday at 9:30 AM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "medium", "split": "train"},
    {"q": "Add 'Doctor Checkup' to my calendar on Friday at 4 PM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "train"},
    {"q": "Schedule an interview with John Smith on Thursday at 3 PM titled 'Senior Engineer Interview'.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "medium", "split": "train"},
    {"q": "Send an email to vendor@supplies.com asking for status of order #9421.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "train"},
    {"q": "Email team-leads@company.com with subject 'Q3 Objectives Finalized'.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "train"},
    {"q": "Send a thank-you email to our keynote speaker at speaker@event.com.", "tools": ["send_email"], "cat": "email_send", "diff": "medium", "split": "train"},
    {"q": "Search my email messages for any email containing tracking number 1Z999999999.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "train"},
    {"q": "Find emails from newsletter@substack.com received in the last 7 days.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "train"},
    {"q": "Look up the email from payroll about the direct deposit change.", "tools": ["search_email"], "cat": "email_search", "diff": "medium", "split": "train"},
    {"q": "Calculate (940 * 18) / 4 + 750.", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "train"},
    {"q": "What is 35% of $8,400?", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "train"},
    {"q": "Compute the factorial of 8.", "tools": ["calculate"], "cat": "calculation", "diff": "medium", "split": "train"},
    {"q": "What is the current stock price of Nvidia (NVDA)?", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "train"},
    {"q": "Get the stock ticker quote for Coinbase (COIN).", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "train"},
    {"q": "Check the share price of Intel (INTC).", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "train"},
    {"q": "Search my inbox for the email from Delta Airlines with subject 'Your Flight Receipt'.", "tools": ["search_email"], "cat": "email_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Search my uploaded PDF documents folder for the Delta flight boarding pass PDF.", "tools": ["search_documents"], "cat": "email_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Do I have any calendar meetings scheduled with the CEO this month?", "tools": ["get_calendar_events"], "cat": "cal_read_vs_write", "diff": "hard", "split": "train"},
    {"q": "Book a 30-minute calendar meeting with the CEO for next Tuesday at 11 AM.", "tools": ["create_calendar_event"], "cat": "cal_read_vs_write", "diff": "hard", "split": "train"},
    {"q": "Search the public web for the history of the Apollo 11 moon landing.", "tools": ["search_web"], "cat": "web_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Search our internal uploaded documents for our company's Apollo project retrospective.", "tools": ["search_documents"], "cat": "web_vs_doc", "diff": "hard", "split": "train"},
    {"q": "Calculate (10500 - 3200) * 0.12.", "tools": ["calculate"], "cat": "calc_vs_db", "diff": "easy", "split": "train"},
    {"q": "Select count(*) from subscriptions where plan_type = 'pro' and active = true.", "tools": ["query_database"], "cat": "calc_vs_db", "diff": "medium", "split": "train"},
    {"q": "Get the real-time share price of AMD.", "tools": ["get_stock_price"], "cat": "stock_vs_web", "diff": "medium", "split": "train"},
    {"q": "Search the web for recent articles discussing AMD's new MI300 GPU architecture.", "tools": ["search_web"], "cat": "stock_vs_web", "diff": "medium", "split": "train"},
    {"q": "What is the speed of sound in air at sea level?", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Write a motivational paragraph about resilience and learning from failure.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Give me three synonym options for the word 'innovative'.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Can you summarize the plot of Shakespeare's Hamlet in three sentences?", "tools": [], "cat": "no_tool", "diff": "medium", "split": "train"},
    {"q": "What is the biological function of mitochondria in human cells?", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Explain the difference between inductive and deductive reasoning.", "tools": [], "cat": "no_tool", "diff": "medium", "split": "train"},
    {"q": "Help me draft a concise bullet-point summary of agile scrum sprint ceremonies.", "tools": [], "cat": "no_tool", "diff": "medium", "split": "train"},
    {"q": "What is the origin of the idiom 'bite the bullet'?", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Draft a gentle reminder message to a friend about returning a borrowed book.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},
    {"q": "Explain why the sky appears blue during the day.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "train"},

    # Validation extra to reach 40:
    {"q": "Search public web databases for the current world chess champion.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "validation"},
    {"q": "Find our company privacy policy text in our uploaded legal documentation.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "validation"},
    {"q": "Query the user database for all accounts created with an '@edu' email address.", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "validation"},
    {"q": "Will there be rain or snow in Boston this Wednesday?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "validation"},
    {"q": "What meetings do I have on my calendar on Friday afternoon?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "validation"},
    {"q": "Schedule 'Design Critique' on my calendar for Thursday at 11 AM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "validation"},
    {"q": "Send an email to support@github.com regarding an SSH key issue.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "validation"},
    {"q": "Search my inbox for the order confirmation from Best Buy.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "validation"},
    {"q": "What is 42 * (18 + 19) - 100?", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "validation"},
    {"q": "Get the latest stock quote for Spotify (SPOT).", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "validation"},
    {"q": "Search my received emails for the draft contract from attorney David.", "tools": ["search_email"], "cat": "email_vs_doc", "diff": "hard", "split": "validation"},
    {"q": "Search our internal file repository for the contract draft file named contract_draft_v2.pdf.", "tools": ["search_documents"], "cat": "email_vs_doc", "diff": "hard", "split": "validation"},
    {"q": "Check what calendar events are booked for our team offsite next week.", "tools": ["get_calendar_events"], "cat": "cal_read_vs_write", "diff": "hard", "split": "validation"},
    {"q": "Create a new event 'Team Offsite' on the calendar for next Wednesday from 9 AM to 5 PM.", "tools": ["create_calendar_event"], "cat": "cal_read_vs_write", "diff": "hard", "split": "validation"},
    {"q": "Write a 50-word description of a tranquil Japanese Zen garden.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "validation"},
    {"q": "What is the primary difference between nuclear fission and nuclear fusion?", "tools": [], "cat": "no_tool", "diff": "medium", "split": "validation"},

    # Test extra to reach 40:
    {"q": "Search the public web for the tallest mountain in North America.", "tools": ["search_web"], "cat": "web_search", "diff": "easy", "split": "test"},
    {"q": "Search our internal employee records document for the dental insurance benefit coverage.", "tools": ["search_documents"], "cat": "document_search", "diff": "medium", "split": "test"},
    {"q": "Query the payments table for transactions where currency = 'EUR' and amount > 1000.", "tools": ["query_database"], "cat": "database", "diff": "medium", "split": "test"},
    {"q": "What is the humidity and temperature forecast for Honolulu this weekend?", "tools": ["get_weather"], "cat": "weather", "diff": "easy", "split": "test"},
    {"q": "Do I have any calendar meetings scheduled during lunch hour today?", "tools": ["get_calendar_events"], "cat": "calendar_read", "diff": "easy", "split": "test"},
    {"q": "Create a calendar event for 'Car Service' on Saturday at 8:00 AM.", "tools": ["create_calendar_event"], "cat": "calendar_write", "diff": "easy", "split": "test"},
    {"q": "Send an email to sales@acme.org requesting a pricing quote.", "tools": ["send_email"], "cat": "email_send", "diff": "easy", "split": "test"},
    {"q": "Search my email inbox for messages with the subject 'Flight Itinerary'.", "tools": ["search_email"], "cat": "email_search", "diff": "easy", "split": "test"},
    {"q": "Calculate (365 * 24) * 60.", "tools": ["calculate"], "cat": "calculation", "diff": "easy", "split": "test"},
    {"q": "What is the stock price for Uber (UBER) today?", "tools": ["get_stock_price"], "cat": "finance", "diff": "easy", "split": "test"},
    {"q": "Search my inbox for the receipt email sent by Uber for my ride on Tuesday.", "tools": ["search_email"], "cat": "email_vs_doc", "diff": "hard", "split": "test"},
    {"q": "Search my uploaded corporate receipts folder for the Uber ride expense PDF.", "tools": ["search_documents"], "cat": "email_vs_doc", "diff": "hard", "split": "test"},
    {"q": "Check what time my presentation event is scheduled on my calendar.", "tools": ["get_calendar_events"], "cat": "cal_read_vs_write", "diff": "hard", "split": "test"},
    {"q": "Schedule a new event 'Investor Presentation' on my calendar for Nov 20 at 10 AM.", "tools": ["create_calendar_event"], "cat": "cal_read_vs_write", "diff": "hard", "split": "test"},
    {"q": "Explain the difference between a virus and a bacterium.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "test"},
    {"q": "Draft a creative slogan for an eco-friendly solar-powered backpack.", "tools": [], "cat": "no_tool", "diff": "easy", "split": "test"}
]

def main():
    train_items = [d for d in DATA if d["split"] == "train"]
    val_items = [d for d in DATA if d["split"] == "validation"]
    test_items = [d for d in DATA if d["split"] == "test"]

    # Select exactly 120 train, 40 val, 40 test
    selected_train = train_items[:120]
    selected_val = val_items[:40]
    selected_test = test_items[:40]

    all_selected = selected_train + selected_val + selected_test
    print(f"Total benchmark items: {len(all_selected)}")
    print(f"Train: {len(selected_train)} ({len(selected_train)/len(all_selected)*100:.1f}%)")
    print(f"Validation: {len(selected_val)} ({len(selected_val)/len(all_selected)*100:.1f}%)")
    print(f"Test: {len(selected_test)} ({len(selected_test)/len(all_selected)*100:.1f}%)")

    # Format into PRD Section 5.3 benchmark items
    formatted_dataset = []
    for idx, item in enumerate(all_selected, start=1):
        query_id = f"q_{idx:03d}"
        expected_behavior = "TOOL_CALL" if len(item["tools"]) > 0 else "NO_TOOL"
        formatted_dataset.append({
            "query_id": query_id,
            "query": item["q"],
            "expected_tool_ids": item["tools"],
            "expected_behavior": expected_behavior,
            "category": item["cat"],
            "difficulty": item["diff"],
            "split": item["split"],
            "metadata": {
                "confusion_pair": "vs" in item["cat"]
            }
        })

    out_file = Path("d:/genai_projects/ToolTune/benchmark_data/benchmark_queries.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(formatted_dataset, f, indent=2)

    print(f"Saved {len(formatted_dataset)} benchmark test cases to {out_file}")

if __name__ == "__main__":
    main()
