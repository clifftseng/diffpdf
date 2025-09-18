try:
    from azure.ai.documentintelligence import DocumentAnalysisClient
    print("Successfully imported DocumentAnalysisClient!")
except ImportError as e:
    print(f"ImportError: {e}")
except Exception as e:
    print(f"An unexpected error occurred: {e}")