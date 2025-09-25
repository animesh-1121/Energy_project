import chromadb
from chromadb.config import Settings
import os
import logging
from pathlib import Path
import hashlib

class VectorStore:
    """
    Vector Store using ChromaDB for storing and searching
    unstructured text documents (maintenance reports, incident summaries).
    """
    
    def __init__(self, persist_directory="./chroma_db"):
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(exist_ok=True)
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Get or create collection
        self.collection_name = "energy_documents"
        try:
            self.collection = self.client.get_collection(name=self.collection_name)
        except:
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Energy management documents and reports"}
            )
        
        self.logger = logging.getLogger(__name__)
    
    def load_documents(self, data_dir="data"):
        """Load and index documents from the data directory"""
        data_path = Path(data_dir)
        
        if not data_path.exists():
            self.logger.warning(f"Data directory not found: {data_path}")
            return False
        
        documents_loaded = 0
        
        # Load maintenance reports
        maintenance_file = data_path / "maintenance_reports.txt"
        if maintenance_file.exists():
            documents_loaded += self._load_text_file(maintenance_file, "maintenance_report")
        
        # Load any other text files in the directory
        for file_path in data_path.glob("*.txt"):
            if file_path.name != "maintenance_reports.txt":
                documents_loaded += self._load_text_file(file_path, "general_report")
        
        self.logger.info(f"Loaded {documents_loaded} documents into vector store")
        return documents_loaded > 0
    
    def _load_text_file(self, file_path, document_type):
        """Load and chunk a text file into the vector store"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            # Split content into chunks (simple paragraph-based chunking)
            chunks = self._chunk_text(content)
            
            documents = []
            metadatas = []
            ids = []
            
            for i, chunk in enumerate(chunks):
                if chunk.strip():  # Only add non-empty chunks
                    # Create unique ID
                    chunk_id = f"{file_path.stem}_{i}_{hashlib.md5(chunk.encode()).hexdigest()[:8]}"
                    
                    documents.append(chunk.strip())
                    metadatas.append({
                        "source_file": str(file_path),
                        "document_type": document_type,
                        "chunk_index": i,
                        "file_name": file_path.name
                    })
                    ids.append(chunk_id)
            
            if documents:
                # Add to collection
                self.collection.add(
                    documents=documents,
                    metadatas=metadatas,
                    ids=ids
                )
                
                self.logger.info(f"Added {len(documents)} chunks from {file_path.name}")
                return len(documents)
            
            return 0
            
        except Exception as e:
            self.logger.error(f"Error loading file {file_path}: {str(e)}")
            return 0
    
    def _chunk_text(self, text, chunk_size=500, overlap=50):
        """Split text into overlapping chunks"""
        # Simple sentence-based chunking
        sentences = text.split('. ')
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            # Add sentence to current chunk
            if len(current_chunk + sentence) < chunk_size:
                current_chunk += sentence + ". "
            else:
                # Save current chunk and start new one
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                
                # Start new chunk with overlap
                current_chunk = sentence + ". "
        
        # Add the last chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def search(self, query, k=5):
        """Search for relevant documents based on query"""
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=k,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Format results
            search_results = []
            if (results and 'documents' in results and results['documents'] and 
                len(results['documents']) > 0 and results['documents'][0] and
                'metadatas' in results and results['metadatas'] and 
                len(results['metadatas']) > 0 and results['metadatas'][0] and
                'distances' in results and results['distances'] and
                len(results['distances']) > 0 and results['distances'][0]):
                
                for i in range(len(results['documents'][0])):
                    result = {
                        'content': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'similarity_score': 1 - results['distances'][0][i]  # Convert distance to similarity
                    }
                    search_results.append(result)
            
            return search_results
            
        except Exception as e:
            self.logger.error(f"Error searching vector store: {str(e)}")
            return []
    
    def add_document(self, content, metadata, document_id=None):
        """Add a single document to the vector store"""
        try:
            if document_id is None:
                document_id = hashlib.md5(content.encode()).hexdigest()
            
            self.collection.add(
                documents=[content],
                metadatas=[metadata],
                ids=[document_id]
            )
            
            self.logger.info(f"Added document with ID: {document_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding document: {str(e)}")
            return False
    
    def get_document_count(self):
        """Get the total number of documents in the collection"""
        try:
            return self.collection.count()
        except Exception as e:
            self.logger.error(f"Error getting document count: {str(e)}")
            return 0
    
    def delete_collection(self):
        """Delete the entire collection"""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.logger.info(f"Deleted collection: {self.collection_name}")
            return True
        except Exception as e:
            self.logger.error(f"Error deleting collection: {str(e)}")
            return False
    
    def get_collection_info(self):
        """Get information about the current collection"""
        try:
            count = self.collection.count()
            
            # Get a sample of documents to show metadata structure
            sample_results = self.collection.query(
                query_texts=["sample"],
                n_results=min(3, count),
                include=['metadatas']
            )
            
            info = {
                'collection_name': self.collection_name,
                'document_count': count,
                'sample_metadata': sample_results['metadatas'][0] if sample_results['metadatas'] else []
            }
            
            return info
            
        except Exception as e:
            self.logger.error(f"Error getting collection info: {str(e)}")
            return {}
    
    def search_by_metadata(self, metadata_filter, k=10):
        """Search documents by metadata filters"""
        try:
            # ChromaDB metadata filtering (implementation depends on version)
            # This is a simplified version - actual implementation may vary
            all_results = self.collection.query(
                query_texts=[""],  # Empty query to get all
                n_results=k,
                include=['documents', 'metadatas'],
                where=metadata_filter
            )
            
            search_results = []
            if all_results['documents'] and all_results['documents'][0]:
                for i in range(len(all_results['documents'][0])):
                    result = {
                        'content': all_results['documents'][0][i],
                        'metadata': all_results['metadatas'][0][i]
                    }
                    search_results.append(result)
            
            return search_results
            
        except Exception as e:
            self.logger.error(f"Error searching by metadata: {str(e)}")
            return []
    
    def semantic_search_with_context(self, query, context_keywords=None, k=5):
        """Perform semantic search with additional context filtering"""
        try:
            # First, perform regular semantic search
            results = self.search(query, k=k*2)  # Get more results for filtering
            
            # If context keywords provided, filter results
            if context_keywords:
                filtered_results = []
                for result in results:
                    content_lower = result['content'].lower()
                    if any(keyword.lower() in content_lower for keyword in context_keywords):
                        filtered_results.append(result)
                
                # Return top k filtered results
                return filtered_results[:k]
            
            return results[:k]
            
        except Exception as e:
            self.logger.error(f"Error in contextual search: {str(e)}")
            return []
    
    def get_similar_documents(self, document_content, k=5):
        """Find documents similar to a given document"""
        try:
            results = self.collection.query(
                query_texts=[document_content],
                n_results=k,
                include=['documents', 'metadatas', 'distances']
            )
            
            similar_docs = []
            if results['documents'] and results['documents'][0]:
                for i in range(len(results['documents'][0])):
                    doc = {
                        'content': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'similarity_score': 1 - results['distances'][0][i]
                    }
                    similar_docs.append(doc)
            
            return similar_docs
            
        except Exception as e:
            self.logger.error(f"Error finding similar documents: {str(e)}")
            return []
    
    def update_document(self, document_id, new_content, new_metadata):
        """Update an existing document"""
        try:
            # ChromaDB doesn't have direct update - we delete and re-add
            self.collection.delete(ids=[document_id])
            self.collection.add(
                documents=[new_content],
                metadatas=[new_metadata],
                ids=[document_id]
            )
            
            self.logger.info(f"Updated document: {document_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error updating document: {str(e)}")
            return False
