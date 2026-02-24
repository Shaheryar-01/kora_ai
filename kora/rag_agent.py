"""
RAG Agent for Bank Policy Documents
"""

import os
import logging
from typing import Optional
from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate

logger = logging.getLogger(__name__)

class PolicyRAGAgent:
    def __init__(self, documents_path: str = "./policy_documents"):
        self.documents_path = documents_path
        self.vector_store = None
        self.embeddings = OpenAIEmbeddings()
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0)
        self.initialized = False
        
    def initialize(self):
        """Load policy documents and create vector store."""
        try:
            if not os.path.exists(self.documents_path):
                logger.warning(f"Policy documents folder not found: {self.documents_path}")
                return False
            
            # Check if folder is empty
            pdf_files = [f for f in os.listdir(self.documents_path) if f.endswith('.pdf')]
            if not pdf_files:
                logger.warning(f"No PDF files found in policy documents folder: {self.documents_path}")
                return False
            
            logger.info(f"Found {len(pdf_files)} PDF files in policy folder")
            
            # Load documents
            loader = DirectoryLoader(
                self.documents_path,
                glob="**/*.pdf",
                loader_cls=PyPDFLoader,
                show_progress=True
            )
            documents = loader.load()
            
            if not documents:
                logger.warning("Failed to load documents from PDFs")
                return False
            
            logger.info(f"Loaded {len(documents)} policy document pages")
            
            # Split into chunks
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                length_function=len
            )
            chunks = text_splitter.split_documents(documents)
            
            logger.info(f"Created {len(chunks)} document chunks")
            
            # Create vector store
            self.vector_store = FAISS.from_documents(chunks, self.embeddings)
            
            # Save vector store to disk for faster loading next time
            self.vector_store.save_local("policy_vector_store")
            
            self.initialized = True
            logger.info("✅ RAG agent initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing RAG agent: {e}")
            return False
    
    def load_existing_vector_store(self):
        """Load previously saved vector store."""
        try:
            if os.path.exists("policy_vector_store"):
                self.vector_store = FAISS.load_local(
                    "policy_vector_store",
                    self.embeddings,
                    allow_dangerous_deserialization=True
                )
                self.initialized = True
                logger.info("✅ Loaded existing vector store")
                return True
        except Exception as e:
            logger.error(f"Error loading vector store: {e}")
        return False
    
    def reinitialize(self):
        """Reinitialize the RAG agent with updated documents."""
        try:
            # Clear existing vector store
            self.vector_store = None
            self.initialized = False
            
            # Delete saved vector store to force rebuild
            import shutil
            if os.path.exists("policy_vector_store"):
                shutil.rmtree("policy_vector_store")
                logger.info("Deleted old vector store")
            
            # Reinitialize with new documents
            success = self.initialize()
            
            if success:
                logger.info("✅ RAG agent reinitialized successfully")
            else:
                logger.warning("⚠️ RAG agent reinitialization failed")
            
            return success
            
        except Exception as e:
            logger.error(f"Error reinitializing RAG agent: {e}")
            return False
    
    def get_documents_list(self):
        """Get list of policy documents."""
        try:
            if not os.path.exists(self.documents_path):
                return []
            
            pdf_files = [f for f in os.listdir(self.documents_path) if f.endswith('.pdf')]
            
            documents = []
            for filename in pdf_files:
                filepath = os.path.join(self.documents_path, filename)
                file_size = os.path.getsize(filepath)
                file_modified = os.path.getmtime(filepath)
                
                documents.append({
                    "filename": filename,
                    "size": file_size,
                    "modified": file_modified
                })
            
            return documents
            
        except Exception as e:
            logger.error(f"Error getting documents list: {e}")
            return []
    
    def query(self, user_message: str, first_name: str = "there") -> str:
        """Query the RAG agent for policy information."""
        try:
            if not self.initialized:
                return f"Sorry {first_name}, our policy database is currently unavailable. Please try again later or contact customer service."
            
            # Create custom prompt
            prompt_template = """You are a helpful banking assistant. Use the following policy documents to answer the question.

If the answer is in the documents, provide a clear, concise response with specific details (fees, rates, requirements, etc.).
If the information is not in the documents, politely say you don't have that specific information and suggest contacting customer service.

Always be professional and friendly.

Context from policy documents:
{context}

Question: {question}

Answer (be specific and include relevant details like amounts, percentages, or requirements):"""
            
            PROMPT = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "question"]
            )
            
            # Create retrieval chain
            qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.vector_store.as_retriever(
                    search_kwargs={"k": 4}  # Retrieve top 4 relevant chunks
                ),
                chain_type_kwargs={"prompt": PROMPT}
            )
            
            # Get response
            response = qa_chain.invoke({"query": user_message})
            
            # Extract answer from response
            if isinstance(response, dict) and "result" in response:
                answer = response["result"]
            else:
                answer = str(response)
            
            logger.info({
                "action": "policy_query_processed",
                "query": user_message,
                "response_length": len(answer)
            })
            
            return answer
            
        except Exception as e:
            logger.error(f"Policy query error: {e}")
            return f"Sorry {first_name}, I encountered an error accessing our policy documents. Please try again or contact customer service."

# Global instance
policy_rag_agent = PolicyRAGAgent()