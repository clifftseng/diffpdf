
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import config
from azure.core.credentials import AzureKeyCredential
from azure.ai.formrecognizer import DocumentAnalysisClient
import fitz  # PyMuPDF
from PIL import Image, ImageTk

class PDFComparatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF 差異比較工具")
        self.root.geometry("800x600")

        # 設定主視窗的行列權重，使其可以縮放
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=4) # 左側區塊佔用 80% 寬度
        self.root.grid_columnconfigure(1, weight=1) # 右側區塊佔用 20% 寬度

        self.pdf1_label_text = tk.StringVar(value="點擊選擇第一個 PDF")
        self.pdf2_label_text = tk.StringVar(value="點擊選擇第二個 PDF")

        # --- 左側主區塊 ---
        left_frame = ttk.Frame(self.root, padding="10")
        left_frame.grid(row=0, column=0, sticky="nsew")
        left_frame.grid_rowconfigure(0, weight=1) # 只有一行
        left_frame.grid_columnconfigure(0, weight=1) # 第一個 PDF 區域
        left_frame.grid_columnconfigure(1, weight=1) # 第二個 PDF 區域

        self.current_page1 = 0
        self.current_page2 = 0
        self.pdf_doc1 = None
        self.pdf_doc2 = None
        self.photo_image1 = None # To prevent garbage collection
        self.photo_image2 = None # To prevent garbage collection

        # 左側第一個 PDF 區域
        pdf_area_1 = ttk.Frame(left_frame, relief="sunken", borderwidth=2)
        pdf_area_1.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self.canvas1 = tk.Canvas(pdf_area_1, bg="white")
        self.canvas1.pack(expand=True, fill="both")
        self.canvas1.bind('<Button-1>', lambda event: self._browse_file(1))
        self.label1_placeholder = ttk.Label(self.canvas1, textvariable=self.pdf1_label_text, anchor="center")
        self.label1_placeholder.place(relx=0.5, rely=0.5, anchor="center")


        # 左側第二個 PDF 區域
        pdf_area_2 = ttk.Frame(left_frame, relief="sunken", borderwidth=2)
        pdf_area_2.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        self.canvas2 = tk.Canvas(pdf_area_2, bg="white")
        self.canvas2.pack(expand=True, fill="both")
        self.canvas2.bind('<Button-1>', lambda event: self._browse_file(2))
        self.label2_placeholder = ttk.Label(self.canvas2, textvariable=self.pdf2_label_text, anchor="center")
        self.label2_placeholder.place(relx=0.5, rely=0.5, anchor="center")

        # --- 右側功能區塊 ---
        right_frame = ttk.Frame(self.root, padding="10")
        right_frame.grid(row=0, column=1, sticky="nsew")
        
        # 使用一個 Frame 來容納按鈕，方便排版
        button_container = ttk.Frame(right_frame)
        button_container.pack(pady=20)

        # 功能按鈕
        compare_button = ttk.Button(button_container, text="開始比較", command=self._start_comparison)
        compare_button.pack(fill="x", pady=5)

        prev_page_button = ttk.Button(button_container, text="上一頁", command=self._prev_page)
        prev_page_button.pack(fill="x", pady=5)

        next_page_button = ttk.Button(button_container, text="下一頁", command=self._next_page)
        next_page_button.pack(fill="x", pady=5)

    def _browse_file(self, pdf_num):
        file_path = filedialog.askopenfilename(
            title=f"選擇 PDF {pdf_num}",
            filetypes=[("PDF files", "*.pdf")]
        )
        if file_path:
            try:
                doc = fitz.open(file_path)
                if pdf_num == 1:
                    self.pdf1_path = file_path
                    self.pdf_doc1 = doc
                    self.current_page1 = 0
                    self.pdf1_label_text.set(f"已載入 PDF 1: {file_path.split('/')[-1]} (頁數: {len(doc)})")
                    self._display_pdf_page(1, self.current_page1)
                else:
                    self.pdf2_path = file_path
                    self.pdf_doc2 = doc
                    self.current_page2 = 0
                    self.pdf2_label_text.set(f"已載入 PDF 2: {file_path.split('/')[-1]} (頁數: {len(doc)})")
                    self._display_pdf_page(2, self.current_page2)
                print(f"PDF {pdf_num} 載入: {file_path}")
            except Exception as e:
                messagebox.showerror("錯誤", f"無法載入 PDF 檔案: {file_path}\n錯誤: {e}")

    def _display_pdf_page(self, pdf_num, page_index):
        canvas = self.canvas1 if pdf_num == 1 else self.canvas2
        pdf_doc = self.pdf_doc1 if pdf_num == 1 else self.pdf_doc2
        photo_image_var = self.photo_image1 if pdf_num == 1 else self.photo_image2
        label_placeholder = self.label1_placeholder if pdf_num == 1 else self.label2_placeholder

        if pdf_doc is None or page_index < 0 or page_index >= len(pdf_doc):
            return

        # Hide the placeholder label
        label_placeholder.place_forget()

        page = pdf_doc.load_page(page_index)
        
        # Get canvas dimensions
        canvas_width = canvas.winfo_width()
        canvas_height = canvas.winfo_height()

        # If canvas dimensions are 1 (initial state), use a default size or wait for resize
        if canvas_width == 1 or canvas_height == 1:
            canvas_width = 400 # Default width
            canvas_height = 550 # Default height (approx A4 aspect ratio)

        # Calculate scaling factor to fit page to canvas
        # Scale to fit the canvas, considering the original page size
        original_page_width = page.rect.width
        original_page_height = page.rect.height

        scale_x = canvas_width / original_page_width
        scale_y = canvas_height / original_page_height
        scale = min(scale_x, scale_y) # Use the smaller scale to fit both dimensions

        # Render page to pixmap with scaling
        mat = fitz.Matrix(scale, scale)
        pix = page.get_pixmap(matrix=mat)

        # Convert pixmap to PIL Image
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        # Convert PIL Image to ImageTk.PhotoImage
        photo_image = ImageTk.PhotoImage(img)

        # Clear previous image and draw new one
        canvas.delete("all")
        canvas.create_image(canvas_width/2, canvas_height/2, image=photo_image, anchor="center")
        
        # Store photo_image to prevent garbage collection
        if pdf_num == 1:
            self.photo_image1 = photo_image
        else:
            self.photo_image2 = photo_image

        # Update current page index
        if pdf_num == 1:
            self.current_page1 = page_index
        else:
            self.current_page2 = page_index

        # --- Draw differences ---
        if hasattr(self, 'differences') and self.differences:
            for diff in self.differences:
                if diff['pdf_num'] == pdf_num and diff['page'] == page_index:
                    polygon = diff['polygon']
                    # Azure DI polygon points are (x, y) tuples
                    # Scale polygon points to canvas coordinates
                    
                    # We need min/max x and y to draw a rectangle
                    x_coords = [polygon[i] for i in range(0, len(polygon), 2)]
                    y_coords = [polygon[i+1] for i in range(0, len(polygon), 2)]
                    
                    print(f"DEBUG: polygon={polygon}")
                    print(f"DEBUG: x_coords={x_coords}, y_coords={y_coords}, scale={scale}")

                    min_x = min(x_coords) * scale
                    max_x = max(x_coords) * scale
                    min_y = min(y_coords) * scale
                    max_y = max(y_coords) * scale

                    # Adjust coordinates to be relative to the image's position on canvas
                    # The image is centered, so we need to offset
                    img_x_offset = (canvas_width - pix.width) / 2
                    img_y_offset = (canvas_height - pix.height) / 2

                    canvas.create_rectangle(
                        min_x + img_x_offset, min_y + img_y_offset,
                        max_x + img_x_offset, max_y + img_y_offset,
                        outline="red", width=2
                    )

    def _analyze_pdf_with_azure(self, pdf_path):
        try:
            document_analysis_client = DocumentAnalysisClient(
                endpoint=config.AZURE_DI_ENDPOINT, credential=AzureKeyCredential(config.AZURE_DI_KEY)
            )
            with open(pdf_path, "rb") as f:
                poller = document_analysis_client.begin_analyze_document(
                    "prebuilt-document", document=f
                )
            result = poller.result()
            return result
        except Exception as e:
            messagebox.showerror("Azure DI 錯誤", f"分析 PDF 失敗: {pdf_path}\n錯誤: {e}")
            return None

    def _start_comparison(self):
        if not self.pdf1_path or not self.pdf2_path:
            messagebox.showwarning("警告", "請先選擇兩個 PDF 檔案。")
            return

        messagebox.showinfo("進度", "正在分析第一個 PDF 檔案，請稍候...")
        result1 = self._analyze_pdf_with_azure(self.pdf1_path)
        if not result1:
            return

        messagebox.showinfo("進度", "正在分析第二個 PDF 檔案，請稍候...")
        result2 = self._analyze_pdf_with_azure(self.pdf2_path)
        if not result2:
            return

        self.azure_result1 = result1
        self.azure_result2 = result2
        messagebox.showinfo("完成", "兩個 PDF 檔案已成功透過 Azure Document Intelligence 分析。")
        print("Azure 分析結果已儲存。")
        
        # Perform comparison
        self.differences = self._compare_documents(self.azure_result1, self.azure_result2)
        messagebox.showinfo("比較完成", f"已找到 {len(self.differences)} 處差異。")
        
        # Display the first page with differences
        self._display_pdf_page(1, self.current_page1)
        self._display_pdf_page(2, self.current_page2)

    def _prev_page(self):
        if self.pdf_doc1 and self.current_page1 > 0:
            self.current_page1 -= 1
            self._display_pdf_page(1, self.current_page1)
        if self.pdf_doc2 and self.current_page2 > 0:
            self.current_page2 -= 1
            self._display_pdf_page(2, self.current_page2)

    def _next_page(self):
        if self.pdf_doc1 and self.current_page1 < len(self.pdf_doc1) - 1:
            self.current_page1 += 1
            self._display_pdf_page(1, self.current_page1)
        if self.pdf_doc2 and self.current_page2 < len(self.pdf_doc2) - 1:
            self.current_page2 += 1
            self._display_pdf_page(2, self.current_page2)

        # TODO: Proceed to Stage 4: Display differences

    def _compare_documents(self, result1, result2):
        differences = []
        
        # Simple word-level comparison for demonstration
        # This can be expanded to compare lines, paragraphs, tables, etc.
        
        # Create dictionaries for quick lookup: {page_num: {word_text: [bounding_boxes]}}
        doc1_words_by_page = {}
        for page_idx, page in enumerate(result1.pages):
            doc1_words_by_page[page_idx] = {}
            for word in page.words:
                text = word.content.lower()
                if text not in doc1_words_by_page[page_idx]:
                    doc1_words_by_page[page_idx][text] = []
                doc1_words_by_page[page_idx][text].append(word.polygon)

        doc2_words_by_page = {}
        for page_idx, page in enumerate(result2.pages):
            doc2_words_by_page[page_idx] = {}
            for word in page.words:
                text = word.content.lower()
                if text not in doc2_words_by_page[page_idx]:
                    doc2_words_by_page[page_idx][text] = []
                doc2_words_by_page[page_idx][text].append(word.polygon)

        # Compare doc1 against doc2
        for page_idx, words_in_page1 in doc1_words_by_page.items():
            if page_idx not in doc2_words_by_page:
                # Entire page missing in doc2, mark all words as difference
                for text, polygons in words_in_page1.items():
                    for polygon in polygons:
                        differences.append({'pdf_num': 1, 'page': page_idx, 'text': text, 'polygon': polygon})
                continue

            words_in_page2 = doc2_words_by_page[page_idx]
            for text, polygons1 in words_in_page1.items():
                if text not in words_in_page2:
                    # Word in doc1 but not in doc2
                    for polygon in polygons1:
                        differences.append({'pdf_num': 1, 'page': page_idx, 'text': text, 'polygon': polygon})
                else:
                    # Word in both, check if bounding boxes are significantly different
                    # This is a very basic check, can be improved
                    if len(polygons1) != len(words_in_page2[text]):
                        # Different number of occurrences
                        for polygon in polygons1:
                            differences.append({'pdf_num': 1, 'page': page_idx, 'text': text, 'polygon': polygon})
                        for polygon in words_in_page2[text]:
                            differences.append({'pdf_num': 2, 'page': page_idx, 'text': text, 'polygon': polygon})
                    else:
                        # For simplicity, if polygons are not identical, mark as diff
                        # A more robust comparison would involve distance metrics
                        for i in range(len(polygons1)):
                            poly1 = polygons1[i]
                            poly2 = words_in_page2[text][i]
                            # Convert polygon points to a comparable format (e.g., flat list)
                            flat_poly1 = [coord for point in poly1 for coord in point]
                            flat_poly2 = [coord for point in poly2 for coord in point]
                            if flat_poly1 != flat_poly2:
                                differences.append({'pdf_num': 1, 'page': page_idx, 'text': text, 'polygon': poly1})
                                differences.append({'pdf_num': 2, 'page': page_idx, 'text': text, 'polygon': poly2})

        # Compare doc2 against doc1 (for words present in doc2 but not doc1)
        for page_idx, words_in_page2 in doc2_words_by_page.items():
            if page_idx not in doc1_words_by_page:
                for text, polygons in words_in_page2.items():
                    for polygon in polygons:
                        differences.append({'pdf_num': 2, 'page': page_idx, 'text': text, 'polygon': polygon})
                continue
            
            words_in_page1 = doc1_words_by_page[page_idx]
            for text, polygons2 in words_in_page2.items():
                if text not in words_in_page1:
                    for polygon in polygons2:
                        differences.append({'pdf_num': 2, 'page': page_idx, 'text': text, 'polygon': polygon})
        
        return differences

if __name__ == "__main__":
    root = tk.Tk()
    app = PDFComparatorApp(root)
    root.mainloop()
