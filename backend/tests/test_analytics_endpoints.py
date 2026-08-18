"""
Test analytics endpoints
"""
import pytest
from httpx import AsyncClient
from src.main import app


@pytest.mark.asyncio
async def test_dashboard_endpoint():
    """Test the dashboard analytics endpoint"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Mock user_id - in production this would come from auth
        response = await client.get("/api/analytics/dashboard?user_id=test-user-123")

        assert response.status_code == 200
        data = response.json()

        # Check response structure
        assert "success" in data
        assert "data" in data

        if data["success"]:
            dashboard_data = data["data"]

            # Verify all expected fields are present
            assert "total_documents" in dashboard_data
            assert "processing_count" in dashboard_data
            assert "completed_today" in dashboard_data
            assert "failed_count" in dashboard_data
            assert "recent_documents" in dashboard_data
            assert "category_distribution" in dashboard_data
            assert "priority_alerts" in dashboard_data

            # Verify data types
            assert isinstance(dashboard_data["total_documents"], int)
            assert isinstance(dashboard_data["processing_count"], int)
            assert isinstance(dashboard_data["recent_documents"], list)
            assert isinstance(dashboard_data["category_distribution"], list)


@pytest.mark.asyncio
async def test_stats_endpoint():
    """Test the analytics stats endpoint"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Test with default 30 days
        response = await client.get("/api/analytics/stats?user_id=test-user-123")

        assert response.status_code == 200
        data = response.json()

        # Check response structure
        assert "success" in data
        assert "data" in data

        if data["success"]:
            stats_data = data["data"]

            # Verify all expected fields are present
            assert "processing_volume" in stats_data
            assert "category_distribution" in stats_data
            assert "priority_distribution" in stats_data
            assert "top_entities" in stats_data
            assert "language_distribution" in stats_data
            assert "success_rate" in stats_data
            assert "avg_processing_time" in stats_data

            # Verify data types
            assert isinstance(stats_data["processing_volume"], list)
            assert isinstance(stats_data["success_rate"], (int, float))
            assert isinstance(stats_data["avg_processing_time"], (int, float))


@pytest.mark.asyncio
async def test_stats_endpoint_with_custom_days():
    """Test the analytics stats endpoint with custom time range"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Test with 7 days
        response = await client.get("/api/analytics/stats?user_id=test-user-123&days=7")

        assert response.status_code == 200
        data = response.json()
        assert "success" in data


@pytest.mark.asyncio
async def test_dashboard_without_user_id():
    """Test dashboard endpoint requires user_id"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/analytics/dashboard")

        # Should either require auth or return error
        # Adjust assertion based on actual auth implementation
        assert response.status_code in [401, 422]  # Unauthorized or Validation Error


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
