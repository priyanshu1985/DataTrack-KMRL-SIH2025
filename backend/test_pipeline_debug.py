"""
Quick test for unified AI pipeline JSON parsing issue.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.services.unified_ai_pipeline import get_unified_pipeline

# Sample text from your logs
SAMPLE_TEXT = """--- Page 1 ---     
Total No. of Questions: 8]
PC-1718
atic-237
[6353]-35
T.E.
SEAT No.:
[Total No. of Pages : 2
Engg) (AI & DS)
(Semester I) (310241)
(2019
Time: 22 Hours]
Instructions to the students:
1) Answer Q....
2) Use of calculator is allowed
3) Figures to the right indicate full marks
"""

async def test_unified_pipeline():
    """Test the unified pipeline with debugging."""
    print("🚀 Testing Unified AI Pipeline")
    
    pipeline = get_unified_pipeline()
    
    try:
        results = await pipeline.process_all(
            text=SAMPLE_TEXT,
            category="OPERATIONAL",
            entity_types=['PERSON', 'ORGANIZATION', 'LOCATION', 'DATE', 'AMOUNT', 'DOCUMENT_ID']
        )
        
        print("✅ Pipeline completed successfully")
        print(f"📊 Extraction entities: {len(results['extraction_result'].entities)}")
        print(f"⚡ Priority: {results['priority_result'].priority_score}/10")
        print(f"📝 Summary points: {len(results['summary_result'].key_points)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(test_unified_pipeline())
    if result:
        print("\n🎉 Test passed - pipeline is working")
    else:
        print("\n💥 Test failed - check the debug output above")