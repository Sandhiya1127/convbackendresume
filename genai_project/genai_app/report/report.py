import os
import base64
import json
import textwrap
import pandas as pd
from django.http import FileResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from fpdf import FPDF
import tempfile
import uuid
import re

# def clean_unicode_text(text):
#     """Clean text by replacing problematic Unicode characters"""
#     if not isinstance(text, str):
#         text = str(text)
    
#     # Handle None or empty values
#     if not text or text.strip() == '':
#         return ''
    
#     # Replace common problematic Unicode characters
#     replacements = {
#         '₹': 'INR ',     # Indian Rupee
#         '€': 'EUR ',     # Euro
#         '£': 'GBP ',     # Pound
#         '¥': 'JPY ',     # Yen
#         '$': 'USD ',     # Dollar (if causing issues)
#         '°': ' deg ',    # Degree symbol
#         '–': '-',        # En dash
#         '—': '-',        # Em dash
#         ''': "'",        # Left single quotation
#         ''': "'",        # Right single quotation
#         '"': '"',        # Left double quotation
#         '"': '"',        # Right double quotation
#         '…': '...',      # Ellipsis
#         '™': '(TM)',     # Trademark
#         '®': '(R)',      # Registered trademark
#         '©': '(C)',      # Copyright
#         '±': '+/-',      # Plus-minus
#         '×': 'x',        # Multiplication sign
#         '÷': '/',        # Division sign
#         '≤': '<=',       # Less than or equal
#         '≥': '>=',       # Greater than or equal
#         '≠': '!=',       # Not equal
#         '√': 'sqrt',     # Square root
#         '∞': 'infinity', # Infinity
#         '∑': 'sum',      # Summation
#         '∆': 'delta',    # Delta
#         'α': 'alpha',    # Greek letters commonly used in data
#         'β': 'beta',
#         'γ': 'gamma',
#         'δ': 'delta',
#         'π': 'pi',
#         'σ': 'sigma',
#         'μ': 'mu',
#         'λ': 'lambda',
#     }
    
#     # Apply replacements
#     for unicode_char, replacement in replacements.items():
#         text = text.replace(unicode_char, replacement)
    
#     # Remove any remaining problematic Unicode characters
#     # Keep only printable ASCII and common extended ASCII
#     text = re.sub(r'[^\x20-\x7E\x80-\xFF]', '?', text)
    
#     # Clean up multiple spaces
#     text = re.sub(r'\s+', ' ', text).strip()
    
#     return text

# # 3. Test function to verify your fix works
# def test_unicode_cleaning():
#     """Test function to verify Unicode cleaning works"""
#     test_cases = [
#         "Revenue: ₹735 million",
#         "Price: €100, £80, ¥1000",
#         "Temperature: 25°C",
#         "Range: 10–50 units",
#         # 'Quote: "Hello World"',
#         "Quote: \"Hello World\"",
#         "Symbol: α, β, γ values",
#         "Math: 2×3=6, 10÷2=5",
#         "Comparison: x≥10, y≤5, a≠b",
#         None,
#         "",
#         123,
#         ["test", "array"]
#     ]
    
#     print("Testing Unicode cleaning:")
#     for i, test in enumerate(test_cases):
#         try:
#             result = clean_unicode_text(test)
#             print(f"{i+1}. Input: {repr(test)} → Output: {repr(result)}")
#         except Exception as e:
#             print(f"{i+1}. Input: {repr(test)} → Error: {e}")

# 4. Enhanced error handling for your generate_response_report function
# Add this at the beginning of your function after extracting data:

def validate_and_clean_data(data):
    """Validate and clean all data before PDF generation"""
    cleaned_data = {}
    
    # Clean all text fields
    text_fields = ['question', 'answer', 'summary', 'recommendation']
    for field in text_fields:
        value = data.get(field, '')
        if value and value != 'N/A':
            cleaned_data[field] = clean_unicode_text(value)
        else:
            cleaned_data[field] = value
    
    # Handle rows data
    rows = data.get('rows', [])
    if rows and isinstance(rows, list):
        cleaned_rows = []
        for row in rows:
            if isinstance(row, dict):
                cleaned_row = {}
                for key, value in row.items():
                    cleaned_row[clean_unicode_text(str(key))] = clean_unicode_text(str(value))
                cleaned_rows.append(cleaned_row)
            else:
                cleaned_rows.append(clean_unicode_text(str(row)))
        cleaned_data['rows'] = cleaned_rows
    else:
        cleaned_data['rows'] = rows
    
    # Keep other fields as is
    cleaned_data['chart_base64'] = data.get('chart_base64')
    cleaned_data['chart_config'] = data.get('chart_config')
    
    return cleaned_data


# @csrf_exempt
# def generate_response_report(request):
#     temp_files = []  # Keep track of temporary files for cleanup
    
#     try:
#         data = json.loads(request.body)
        
#         # Extract data
#         question = data.get("question", "No Question")
#         answer = data.get("answer", "No Answer")
#         summary = data.get("summary", "N/A")
#         recommendation = data.get("recommendation", "N/A")
#         rows = data.get("rows", [])
#         chart_base64 = data.get("chart_base64", None)
        
#         # Create DataFrame
#         df = pd.DataFrame(rows) if rows else pd.DataFrame()
        
#         # Initialize PDF
#         pdf = ReportPDF()
#         pdf.add_page()
        
#         # === TITLE SECTION ===
#         pdf.set_font(pdf.font_family, "B", 16)
#         pdf.safe_cell(0, 15, "Analysis Report", ln=True, align='C')
#         pdf.ln(5)
        
#         # === QUESTION SECTION ===
#         pdf.set_font(pdf.font_family, "B", 12)
#         pdf.safe_cell(0, 10, "Question:", ln=True)
#         pdf.set_font(pdf.font_family, "", 11)
#         wrapped_question = wrap_text(question, width=90)
#         pdf.safe_multi_cell(0, 8, wrapped_question)
#         pdf.ln(5)
        
#         # === ANSWER SECTION ===
#         if answer and answer != "No Answer":
#             pdf.set_font(pdf.font_family, "B", 12)
#             pdf.safe_cell(0, 10, "Answer:", ln=True)
#             pdf.set_font(pdf.font_family, "", 11)
#             wrapped_answer = wrap_text(answer, width=90)
#             pdf.safe_multi_cell(0, 8, wrapped_answer)
#             pdf.ln(5)
        
#         # === SUMMARY SECTION ===
#         if summary and summary != "N/A":
#             pdf.set_font(pdf.font_family, "B", 12)
#             pdf.safe_cell(0, 10, "Summary:", ln=True)
#             pdf.set_font(pdf.font_family, "", 11)
#             wrapped_summary = wrap_text(summary, width=90)
#             pdf.safe_multi_cell(0, 8, wrapped_summary)
#             pdf.ln(5)
        
#         # === RECOMMENDATION SECTION ===
#         if recommendation and recommendation != "N/A":
#             pdf.set_font(pdf.font_family, "B", 12)
#             pdf.safe_cell(0, 10, "Recommendation:", ln=True)
#             pdf.set_font(pdf.font_family, "", 11)
#             wrapped_recommendation = wrap_text(recommendation, width=90)
#             pdf.safe_multi_cell(0, 8, wrapped_recommendation)
#             pdf.ln(10)
        
#         # === CHART SECTION ===
#         if chart_base64 and isinstance(chart_base64, str):
#             try:
#                 # Handle different base64 formats
#                 if "base64," in chart_base64:
#                     img_data = chart_base64.split("base64,")[-1]
#                 else:
#                     img_data = chart_base64
                
#                 # Create temporary file for chart
#                 with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
#                     temp_file.write(base64.b64decode(img_data))
#                     chart_path = temp_file.name
#                     temp_files.append(chart_path)
                
#                 # Add chart to PDF
#                 pdf.set_font(pdf.font_family, "B", 12)
#                 pdf.safe_cell(0, 10, "Chart:", ln=True)
#                 pdf.ln(5)
                
#                 # Calculate image dimensions to fit page
#                 page_width = pdf.w - 20  # Account for margins
#                 max_width = min(page_width, 160)
                
#                 # Get current y position and check if we need a new page
#                 current_y = pdf.get_y()
#                 if current_y > 200:  # If too low on page, start new page
#                     pdf.add_page()
                
#                 pdf.image(chart_path, x=10, w=max_width)
#                 pdf.ln(10)
                
#             except Exception as img_err:
#                 print(f"Chart embedding error: {img_err}")
#                 pdf.set_font(pdf.font_family, "I", 10)
#                 pdf.safe_cell(0, 8, "Chart could not be embedded in the report.", ln=True)
#                 pdf.ln(5)
        
#         # === DATA TABLE SECTION ===
#         if not df.empty:
#             # Start new page for table if needed
#             if pdf.get_y() > 150:
#                 pdf.add_page()
            
#             pdf.set_font(pdf.font_family, "B", 12)
#             pdf.safe_cell(0, 10, f"Data Table (Top {min(15, len(df))} rows):", ln=True)
#             pdf.ln(5)
            
#             # Calculate column widths
#             num_cols = len(df.columns)
#             page_width = pdf.w - 20  # Account for margins
#             col_width = min(page_width / num_cols, 35)  # Max 35 units per column
#             row_height = 8
            
#             # Table headers
#             pdf.set_font(pdf.font_family, "B", 9)
#             pdf.set_fill_color(200, 220, 255)  # Light blue background
            
#             for col in df.columns:
#                 header_text = truncate_text(str(col), 20)
#                 pdf.safe_cell(col_width, row_height, header_text, border=1, align='C', fill=True)
#             pdf.ln()
            
#             # Table data
#             pdf.set_font(pdf.font_family, "", 8)
#             pdf.set_fill_color(245, 245, 245)  # Light gray for alternate rows
            
#             for idx, (_, row) in enumerate(df.head(15).iterrows()):
#                 fill = idx % 2 == 0  # Alternate row colors
                
#                 for val in row:
#                     cell_text = truncate_text(str(val), 22)
#                     pdf.safe_cell(col_width, row_height, cell_text, border=1, align='C', fill=fill, ln=0)
#                 pdf.ln()
            
#             pdf.ln(5)
        
#         # === SUMMARY STATISTICS ===
#         if not df.empty:
#             numeric_cols = df.select_dtypes(include=['number']).columns
#             if len(numeric_cols) > 0:
#                 pdf.set_font(pdf.font_family, "B", 12)
#                 pdf.safe_cell(0, 10, "Data Summary:", ln=True)
#                 pdf.set_font(pdf.font_family, "", 10)
                
#                 pdf.safe_cell(0, 8, f"Total Rows: {len(df)}", ln=True)
#                 pdf.safe_cell(0, 8, f"Total Columns: {len(df.columns)}", ln=True)
#                 pdf.safe_cell(0, 8, f"Numeric Columns: {len(numeric_cols)}", ln=True)
        
#         # === GENERATE OUTPUT FILE ===
#         # Create unique filename
#         safe_question = "".join(c for c in question[:20] if c.isalnum() or c in (' ', '-', '_')).strip()
#         safe_question = safe_question.replace(' ', '_')
#         unique_id = str(uuid.uuid4())[:8]
        
#         output_dir = "output"
#         os.makedirs(output_dir, exist_ok=True)
        
#         output_filename = f"{output_dir}/report_{safe_question}_{unique_id}.pdf"
#         pdf.output(output_filename)
        
#         # Create response
#         response = FileResponse(
#             open(output_filename, "rb"), 
#             as_attachment=True, 
#             filename="Analysis_Report.pdf"
#         )
        
#         # Clean up temporary files after a delay (you might want to use a background task)
#         import threading
#         def cleanup_files():
#             import time
#             time.sleep(30)  # Wait 30 seconds before cleanup
#             try:
#                 for temp_file in temp_files:
#                     if os.path.exists(temp_file):
#                         os.remove(temp_file)
#                 if os.path.exists(output_filename):
#                     os.remove(output_filename)
#             except Exception as e:
#                 print(f"Cleanup error: {e}")
        
#         cleanup_thread = threading.Thread(target=cleanup_files)
#         cleanup_thread.daemon = True
#         cleanup_thread.start()
        
#         return response
        
#     except json.JSONDecodeError:
#         return JsonResponse({"error": "Invalid JSON data"}, status=400)
#     except Exception as e:
#         # Clean up temporary files on error
#         for temp_file in temp_files:
#             try:
#                 if os.path.exists(temp_file):
#                     os.remove(temp_file)
#             except:
#                 pass
        
#         import traceback
#         print("❌ PDF generation error:", e)
#         traceback.print_exc()



import os
import base64
import json
import textwrap
import pandas as pd
from django.http import FileResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from fpdf import FPDF
import tempfile
import uuid
import re
from datetime import datetime


def clean_unicode_text(text):
    """Clean text by replacing problematic Unicode characters"""
    if not isinstance(text, str):
        text = str(text)
    
    if not text or text.strip() == '':
        return ''
    
    replacements = {
        '₹': 'INR ',
        '€': 'EUR ',
        '£': 'GBP ',
        '¥': 'JPY ',
        '$': 'USD ',
        '°': ' deg ',
        '–': '-',
        '—': '-',
        ''': "'",
        ''': "'",
        '"': '"',
        '"': '"',
        '…': '...',
        '™': '(TM)',
        '®': '(R)',
        '©': '(C)',
        '±': '+/-',
        '×': 'x',
        '÷': '/',
        '≤': '<=',
        '≥': '>=',
        '≠': '!=',
        '√': 'sqrt',
        '∞': 'infinity',
    }
    
    for unicode_char, replacement in replacements.items():
        text = text.replace(unicode_char, replacement)
    
    text = re.sub(r'[^\x20-\x7E\x80-\xFF]', '?', text)
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def wrap_text(text, width=100):
    """Wrap text to specified width with Unicode cleaning"""
    if not isinstance(text, str):
        text = str(text)
    text = clean_unicode_text(text)
    return "\n".join(textwrap.wrap(text, width=width, break_long_words=False))


def truncate_text(text, max_length=25):
    """Truncate text for table cells with Unicode cleaning"""
    if not isinstance(text, str):
        text = str(text)
    text = clean_unicode_text(text)
    return text[:max_length-3] + "..." if len(text) > max_length else text


class BusinessReportPDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=15)
        self.font_family = 'Arial'
        
    def header(self):
        """Professional header with logo placeholder"""
        self.set_font('Arial', 'B', 14)
        self.set_text_color(41, 128, 185)  # Professional blue
        self.cell(0, 10, 'Prowesstics AI Analytics Report', 0, 1, 'C')
        self.set_draw_color(41, 128, 185)
        self.line(10, 20, 200, 20)
        self.ln(3)
    
    def footer(self):
        """Professional footer"""
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'Page {self.page_no()} | Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}', 0, 0, 'C')
    
    def chapter_title(self, title, icon=''):
        """Add a formatted chapter title"""
        self.set_font('Arial', 'B', 13)
        self.set_fill_color(240, 248, 255)  # Light blue background
        self.set_text_color(0, 0, 0)
        self.cell(0, 10, f'{icon} {title}', 0, 1, 'L', True)
        self.ln(2)
    
    def chapter_body(self, text):
        """Add formatted body text"""
        self.set_font('Arial', '', 10)
        self.set_text_color(50, 50, 50)
        self.multi_cell(0, 6, text)
        self.ln(4)
    
    def add_bullet_point(self, text, level=0):
        """Add formatted bullet point"""
        indent = 10 + (level * 5)
        self.set_x(indent)
        self.set_font('Arial', '', 10)
        bullet = chr(149)  # Bullet character
        self.cell(5, 6, bullet, 0, 0)
        self.multi_cell(0, 6, text)
    
    def safe_cell(self, w, h, txt='', border=0, ln=0, align='', fill=False):
        """Safe cell method that handles encoding"""
        try:
            txt = clean_unicode_text(str(txt))
            self.cell(w, h, txt, border, ln, align, fill)
        except Exception as e:
            print(f"Cell error: {e}")
            self.cell(w, h, '?', border, ln, align, fill)
    
    def safe_multi_cell(self, w, h, txt='', border=0, align='L', fill=False):
        """Safe multi_cell method that handles encoding"""
        try:
            txt = clean_unicode_text(str(txt))
            self.multi_cell(w, h, txt, border, align, fill)
        except Exception as e:
            print(f"Multi-cell error: {e}")
            self.multi_cell(w, h, '?', border, align, fill)


@csrf_exempt
def generate_response_report(request):
    temp_files = []
    
    try:
        data = json.loads(request.body)
        
        # Extract and clean all data
        question = clean_unicode_text(data.get("question", "No Question"))
        answer = clean_unicode_text(data.get("answer", ""))
        summary = clean_unicode_text(data.get("summary", ""))
        recommendation = clean_unicode_text(data.get("recommendation", ""))
        rows = data.get("rows", [])
        chart_base64 = data.get("chart_base64", None)
        sql = data.get("sql", "")
        
        # Extract insights from narrative
        narrative = data.get("narrative", {})
        conversational_opener = clean_unicode_text(narrative.get("opener", "") or data.get("conversational_opener", ""))
        insights = narrative.get("insights", [])
        if insights and isinstance(insights, list):
            insights = [clean_unicode_text(str(i)) for i in insights]
        
        # Create DataFrame
        df = pd.DataFrame(rows) if rows else pd.DataFrame()
        
        # Initialize PDF
        pdf = BusinessReportPDF()
        pdf.add_page()
        
        # === EXECUTIVE SUMMARY SECTION ===
        pdf.chapter_title("Executive Summary", "📊")
        
        # Question/Query
        pdf.set_font('Arial', 'B', 11)
        pdf.set_text_color(0, 0, 0)
        pdf.safe_cell(0, 8, "Business Question:", ln=True)
        pdf.chapter_body(wrap_text(question, width=95))
        
        # Conversational Opener (if available)
        if conversational_opener:
            pdf.chapter_body(wrap_text(conversational_opener, width=95))
        
        # === KEY INSIGHTS SECTION ===
        if insights and len(insights) > 0:
            pdf.chapter_title("Key Insights", "💡")
            for idx, insight in enumerate(insights, 1):
                cleaned_insight = clean_unicode_text(str(insight))
                if cleaned_insight.strip():
                    pdf.add_bullet_point(wrap_text(cleaned_insight, width=92))
                    pdf.ln(2)
        
        # === DETAILED ANALYSIS SECTION ===
        if summary and summary != "N/A" and summary.strip():
            pdf.chapter_title("Detailed Analysis", "📈")
            pdf.chapter_body(wrap_text(summary, width=95))
        
        # === ANSWER SECTION (if different from summary) ===
        if answer and answer != "No Answer" and answer.strip() and answer != summary:
            pdf.chapter_title("Analysis Results", "✓")
            pdf.chapter_body(wrap_text(answer, width=95))
        
        # === CHART VISUALIZATION ===
        if chart_base64 and isinstance(chart_base64, str):
            try:
                # Handle different base64 formats
                if "base64," in chart_base64:
                    img_data = chart_base64.split("base64,")[-1]
                else:
                    img_data = chart_base64
                
                # Decode and save to temporary file
                img_bytes = base64.b64decode(img_data)
                
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
                    temp_file.write(img_bytes)
                    chart_path = temp_file.name
                    temp_files.append(chart_path)
                
                # Add new page for chart if needed
                if pdf.get_y() > 200:
                    pdf.add_page()
                
                pdf.chapter_title("Data Visualization", "📊")
                
                # Calculate dimensions
                page_width = pdf.w - 20
                max_width = min(page_width, 170)
                
                # Center the image
                x_position = (pdf.w - max_width) / 2
                
                pdf.image(chart_path, x=x_position, w=max_width)
                pdf.ln(10)
                
            except Exception as img_err:
                print(f"Chart embedding error: {img_err}")
                import traceback
                traceback.print_exc()
                pdf.chapter_title("Data Visualization", "📊")
                pdf.set_font('Arial', 'I', 10)
                pdf.set_text_color(200, 0, 0)
                pdf.safe_cell(0, 8, "Chart could not be embedded. Please ensure chart is properly captured.", ln=True)
                pdf.ln(5)
        
        # === RECOMMENDATIONS SECTION ===
        if recommendation and recommendation != "N/A" and recommendation.strip():
            pdf.chapter_title("Recommendations", "🎯")
            
            # Split recommendations into points
            rec_points = [p.strip() for p in re.split(r'[.;]\s+', recommendation) if p.strip()]
            
            for point in rec_points:
                if len(point) > 10:  # Filter out very short fragments
                    pdf.add_bullet_point(wrap_text(point, width=92))
                    pdf.ln(2)
        
        # === DATA TABLE SECTION ===
        if not df.empty:
            # Add new page for table
            pdf.add_page()
            pdf.chapter_title("Supporting Data", "📋")
            
            # Show row count info
            pdf.set_font('Arial', 'I', 9)
            pdf.set_text_color(100, 100, 100)
            pdf.safe_cell(0, 6, f"Displaying top {min(20, len(df))} rows out of {len(df)} total rows", ln=True)
            pdf.ln(3)
            
            # Calculate column widths dynamically
            num_cols = len(df.columns)
            page_width = pdf.w - 20
            col_width = min(page_width / num_cols, 40)
            row_height = 7
            
            # Table headers
            pdf.set_font('Arial', 'B', 8)
            pdf.set_fill_color(52, 152, 219)  # Professional blue
            pdf.set_text_color(255, 255, 255)
            
            for col in df.columns:
                header_text = truncate_text(str(col), 18)
                pdf.safe_cell(col_width, row_height, header_text, border=1, align='C', fill=True)
            pdf.ln()
            
            # Table data with alternating colors
            pdf.set_font('Arial', '', 7)
            pdf.set_text_color(0, 0, 0)
            
            for idx, (_, row) in enumerate(df.head(20).iterrows()):
                # Alternate row colors
                if idx % 2 == 0:
                    pdf.set_fill_color(240, 248, 255)  # Light blue
                else:
                    pdf.set_fill_color(255, 255, 255)  # White
                
                for val in row:
                    cell_text = truncate_text(str(val), 20)
                    pdf.safe_cell(col_width, row_height, cell_text, border=1, align='C', fill=True)
                pdf.ln()
            
            pdf.ln(5)
            
            # === DATA SUMMARY STATISTICS ===
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                pdf.set_font('Arial', 'B', 10)
                pdf.set_text_color(0, 0, 0)
                pdf.safe_cell(0, 8, "Dataset Summary:", ln=True)
                pdf.set_font('Arial', '', 9)
                
                pdf.safe_cell(0, 6, f"Total Records: {len(df):,}", ln=True)
                pdf.safe_cell(0, 6, f"Total Attributes: {len(df.columns)}", ln=True)
                pdf.safe_cell(0, 6, f"Numeric Attributes: {len(numeric_cols)}", ln=True)
                
                # Add some basic statistics for numeric columns
                if len(numeric_cols) > 0:
                    pdf.ln(3)
                    pdf.set_font('Arial', 'B', 9)
                    pdf.safe_cell(0, 6, "Numeric Column Statistics:", ln=True)
                    pdf.set_font('Arial', '', 8)
                    
                    for col in list(numeric_cols)[:3]:  # Show first 3 numeric columns
                        try:
                            col_stats = df[col].describe()
                            pdf.safe_cell(0, 5, f"  {col}: Mean={col_stats['mean']:.2f}, Min={col_stats['min']:.2f}, Max={col_stats['max']:.2f}", ln=True)
                        except:
                            pass
        
        # === SQL QUERY SECTION (Optional) ===
        if sql and sql.strip():
            pdf.add_page()
            pdf.chapter_title("Technical Details", "⚙️")
            pdf.set_font('Arial', 'B', 10)
            pdf.safe_cell(0, 8, "Generated SQL Query:", ln=True)
            pdf.set_font('Courier', '', 8)
            pdf.set_fill_color(245, 245, 245)
            
            # Format SQL with line breaks
            sql_formatted = wrap_text(sql, width=100)
            pdf.safe_multi_cell(0, 5, sql_formatted, border=1, fill=True)
        
        # === GENERATE OUTPUT FILE ===
        safe_question = "".join(c for c in question[:30] if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_question = safe_question.replace(' ', '_')
        unique_id = str(uuid.uuid4())[:8]
        
        output_dir = "output"
        os.makedirs(output_dir, exist_ok=True)
        
        output_filename = f"{output_dir}/Business_Report_{safe_question}_{unique_id}.pdf"
        pdf.output(output_filename)
        
        # Create response
        response = FileResponse(
            open(output_filename, "rb"), 
            as_attachment=True, 
            filename=f"Analysis_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        )
        
        # Cleanup function
        import threading
        def cleanup_files():
            import time
            time.sleep(30)
            try:
                for temp_file in temp_files:
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
                if os.path.exists(output_filename):
                    os.remove(output_filename)
            except Exception as e:
                print(f"Cleanup error: {e}")
        
        cleanup_thread = threading.Thread(target=cleanup_files)
        cleanup_thread.daemon = True
        cleanup_thread.start()
        
        return response
        
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON data"}, status=400)
    except Exception as e:
        # Clean up temporary files on error
        for temp_file in temp_files:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
            except:
                pass
        
        import traceback
        print("❌ PDF generation error:", e)
        traceback.print_exc()
        return JsonResponse({"error": f"Report generation failed: {str(e)}"}, status=500)
    #     return JsonResponse({"error": f"Report generation failed: {str(e)}"}, status=500): 'USD ',  # Dollar (if needed)
    #     '°': ' deg ', # Degree symbol
    #     '–': '-',     # En dash
    #     '—': '-',     # Em dash
    #     ''': "'",     # Left single quotation
    #     ''': "'",     # Right single quotation
    #     '"': '"',     # Left double quotation
    #     '"': '"',     # Right double quotation
    #     '…': '...',   # Ellipsis
    #     '™': '(TM)',  # Trademark
    #     '®': '(R)',   # Registered trademark
    #     '©': '(C)',   # Copyright
    # }
    
    # for unicode_char, replacement in replacements.items():
    #     text = text.replace(unicode_char, replacement)
    
    # # Remove any remaining problematic Unicode characters
    # # Keep only printable ASCII and common extended ASCII
    # text = re.sub(r'[^\x20-\x7E\x80-\xFF]', '?', text)
    
    # return text


def validate_and_clean_data(data):
    """Validate and clean all data before PDF generation"""
    cleaned_data = {}
    
    # Clean all text fields
    text_fields = ['question', 'answer', 'summary', 'recommendation']
    for field in text_fields:
        value = data.get(field, '')
        if value and value != 'N/A':
            cleaned_data[field] = clean_unicode_text(value)
        else:
            cleaned_data[field] = value
    
    # Handle rows data
    rows = data.get('rows', [])
    if rows and isinstance(rows, list):
        cleaned_rows = []
        for row in rows:
            if isinstance(row, dict):
                cleaned_row = {}
                for key, value in row.items():
                    cleaned_row[clean_unicode_text(str(key))] = clean_unicode_text(str(value))
                cleaned_rows.append(cleaned_row)
            else:
                cleaned_rows.append(clean_unicode_text(str(row)))
        cleaned_data['rows'] = cleaned_rows
    else:
        cleaned_data['rows'] = rows
    
    # Keep other fields as is
    cleaned_data['chart_base64'] = data.get('chart_base64')
    cleaned_data['chart_config'] = data.get('chart_config')
    
    return cleaned_data

def debug_unicode_issues(text):
    """Debug function to identify problematic Unicode characters"""
    if not isinstance(text, str):
        text = str(text)
    
    problematic_chars = []
    for i, char in enumerate(text):
        if ord(char) > 255:  # Characters outside Latin-1 range
            problematic_chars.append((i, char, ord(char), hex(ord(char))))
    
    if problematic_chars:
        print("Found problematic Unicode characters:")
        for pos, char, code, hex_code in problematic_chars:
            print(f"  Position {pos}: '{char}' (Unicode: {code}, Hex: {hex_code})")
    else:
        print("No problematic Unicode characters found.")
    
    return problematic_chars

def wrap_text(text, width=100):
    """Wrap text to specified width with Unicode cleaning"""
    if not isinstance(text, str):
        text = str(text)
    text = clean_unicode_text(text)
    return "\n".join(textwrap.wrap(text, width=width, break_long_words=True))

def truncate_text(text, max_length=25):
    """Truncate text for table cells with Unicode cleaning"""
    if not isinstance(text, str):
        text = str(text)
    text = clean_unicode_text(text)
    return text[:max_length-3] + "..." if len(text) > max_length else text

class ReportPDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=15)
        # Set encoding to handle extended characters better
        try:
            self.add_font('DejaVu', '', 'DejaVuSansCondensed.ttf', uni=True)
            self.font_family = 'DejaVu'
        except:
            # Fallback to Arial with latin-1 encoding
            self.font_family = 'Arial'
    
    def header(self):
        """Add header to each page"""
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'Prowesstics AI Analytics Report', 0, 1, 'C')
        self.ln(5)
    
    def footer(self):
        """Add footer to each page"""
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

@csrf_exempt
def generate_response_report(request):
    temp_files = []  # Keep track of temporary files for cleanup
    
    try:
        data = json.loads(request.body)
        
        # Extract data
        question = data.get("question", "No Question")
        answer = data.get("answer", "No Answer")
        summary = data.get("summary", "N/A")
        recommendation = data.get("recommendation", "N/A")
        rows = data.get("rows", [])
        chart_base64 = data.get("chart_base64", None)
        
        # Create DataFrame
        df = pd.DataFrame(rows) if rows else pd.DataFrame()
        
        # Initialize PDF
        pdf = ReportPDF()
        pdf.add_page()
        
        # === TITLE SECTION ===
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 15, "Analysis Report", ln=True, align='C')
        pdf.ln(5)
        
        # === QUESTION SECTION ===
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Question:", ln=True)
        pdf.set_font("Arial", "", 11)
        wrapped_question = wrap_text(question, width=90)
        pdf.multi_cell(0, 8, wrapped_question)
        pdf.ln(5)
        
        # === ANSWER SECTION ===
        if answer and answer != "No Answer":
            pdf.set_font("Arial", "B", 12)
            pdf.cell(0, 10, "Answer:", ln=True)
            pdf.set_font("Arial", "", 11)
            wrapped_answer = wrap_text(answer, width=90)
            pdf.multi_cell(0, 8, wrapped_answer)
            pdf.ln(5)
        
        # === SUMMARY SECTION ===
        if summary and summary != "N/A":
            pdf.set_font("Arial", "B", 12)
            pdf.cell(0, 10, "Summary:", ln=True)
            pdf.set_font("Arial", "", 11)
            wrapped_summary = wrap_text(summary, width=90)
            pdf.multi_cell(0, 8, wrapped_summary)
            pdf.ln(5)
        
        # === RECOMMENDATION SECTION ===
        if recommendation and recommendation != "N/A":
            pdf.set_font("Arial", "B", 12)
            pdf.cell(0, 10, "Recommendation:", ln=True)
            pdf.set_font("Arial", "", 11)
            wrapped_recommendation = wrap_text(recommendation, width=90)
            pdf.multi_cell(0, 8, wrapped_recommendation)
            pdf.ln(10)
        
        # === CHART SECTION ===
        if chart_base64 and isinstance(chart_base64, str):
            try:
                # Handle different base64 formats
                if "base64," in chart_base64:
                    img_data = chart_base64.split("base64,")[-1]
                else:
                    img_data = chart_base64
                
                # Create temporary file for chart
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
                    temp_file.write(base64.b64decode(img_data))
                    chart_path = temp_file.name
                    temp_files.append(chart_path)
                
                # Add chart to PDF
                pdf.set_font("Arial", "B", 12)
                pdf.cell(0, 10, "Chart:", ln=True)
                pdf.ln(5)
                
                # Calculate image dimensions to fit page
                page_width = pdf.w - 20  # Account for margins
                max_width = min(page_width, 160)
                
                # Get current y position and check if we need a new page
                current_y = pdf.get_y()
                if current_y > 200:  # If too low on page, start new page
                    pdf.add_page()
                
                pdf.image(chart_path, x=10, w=max_width)
                pdf.ln(10)
                
            except Exception as img_err:
                print(f"Chart embedding error: {img_err}")
                pdf.set_font("Arial", "I", 10)
                pdf.cell(0, 8, "⚠️ Chart could not be embedded in the report.", ln=True)
                pdf.ln(5)
        
        # === DATA TABLE SECTION ===
        if not df.empty:
            # Start new page for table if needed
            if pdf.get_y() > 150:
                pdf.add_page()
            
            pdf.set_font("Arial", "B", 12)
            pdf.cell(0, 10, f"Data Table (Top {min(15, len(df))} rows):", ln=True)
            pdf.ln(5)
            
            # Calculate column widths
            num_cols = len(df.columns)
            page_width = pdf.w - 20  # Account for margins
            col_width = min(page_width / num_cols, 35)  # Max 35 units per column
            row_height = 8
            
            # Table headers
            pdf.set_font("Arial", "B", 9)
            pdf.set_fill_color(200, 220, 255)  # Light blue background
            
            for col in df.columns:
                header_text = truncate_text(str(col), 20)
                pdf.cell(col_width, row_height, header_text, border=1, align='C', fill=True)
            pdf.ln()
            
            # Table data
            pdf.set_font("Arial", "", 8)
            pdf.set_fill_color(245, 245, 245)  # Light gray for alternate rows
            
            for idx, (_, row) in enumerate(df.head(15).iterrows()):
                fill = idx % 2 == 0  # Alternate row colors
                
                for val in row:
                    cell_text = truncate_text(str(val), 22)
                    pdf.cell(col_width, row_height, cell_text, border=1, align='C', fill=fill, ln=0)
                pdf.ln()
            
            pdf.ln(5)
        
        # === SUMMARY STATISTICS ===
        if not df.empty:
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                pdf.set_font("Arial", "B", 12)
                pdf.cell(0, 10, "Data Summary:", ln=True)
                pdf.set_font("Arial", "", 10)
                
                pdf.cell(0, 8, f"Total Rows: {len(df)}", ln=True)
                pdf.cell(0, 8, f"Total Columns: {len(df.columns)}", ln=True)
                pdf.cell(0, 8, f"Numeric Columns: {len(numeric_cols)}", ln=True)
        
        # === GENERATE OUTPUT FILE ===
        # Create unique filename
        safe_question = "".join(c for c in question[:20] if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_question = safe_question.replace(' ', '_')
        unique_id = str(uuid.uuid4())[:8]
        
        output_dir = "output"
        os.makedirs(output_dir, exist_ok=True)
        
        output_filename = f"{output_dir}/report_{safe_question}_{unique_id}.pdf"
        pdf.output(output_filename)
        
        # Create response
        response = FileResponse(
            open(output_filename, "rb"), 
            as_attachment=True, 
            filename="Analysis_Report.pdf"
        )
        
        # Clean up temporary files after a delay (you might want to use a background task)
        import threading
        def cleanup_files():
            import time
            time.sleep(30)  # Wait 30 seconds before cleanup
            try:
                for temp_file in temp_files:
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
                if os.path.exists(output_filename):
                    os.remove(output_filename)
            except Exception as e:
                print(f"Cleanup error: {e}")
        
        cleanup_thread = threading.Thread(target=cleanup_files)
        cleanup_thread.daemon = True
        cleanup_thread.start()
        
        return response
        
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON data"}, status=400)
    except Exception as e:
        # Clean up temporary files on error
        for temp_file in temp_files:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
            except:
                pass
        
        import traceback
        print("❌ PDF generation error:", e)
        traceback.print_exc()
        return JsonResponse({"error": f"Report generation failed: {str(e)}"}, status=500)