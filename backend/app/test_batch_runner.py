import asyncio
import json
import logging
import sys
import os

# Ensure backend path is in Python module path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal, engine, Base
from app.services.pipeline_service import PipelineService
from app.services.batch_service import BatchService
from app import models

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_batch_runner")

async def test_rocketride_compliance():
    logger.info("Initializing database tables...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Seed test incidents if database is empty
        count = db.query(models.Incident).count()
        if count == 0:
            logger.info("Seeding test incidents...")
            inc1 = models.Incident(
                incident_type="Fire / Explosion",
                description="Major structural fire in commercial complex. 15 people reported trapped with heavy smoke.",
                location_lat=51.5074,
                location_lng=-0.1278,
                location_name="Building B, City Center",
                demo_mode=True
            )
            inc2 = models.Incident(
                incident_type="Road Traffic Collision",
                description="Two vehicle collision on highway A4. No fire or smoke reported.",
                location_lat=51.515,
                location_lng=-0.141,
                location_name="Highway A4 Junction 2",
                demo_mode=True
            )
            db.add_all([inc1, inc2])
            db.commit()

        incidents = db.query(models.Incident).all()
        inc_ids = [inc.id for inc in incidents]
        logger.info(f"Target incident IDs for batch test: {inc_ids}")

        # 1. Test single pipeline run with RocketRide SDK runner helper
        pipeline_service = PipelineService()
        sdk_res = await pipeline_service.execute_rocketride_sdk_pipeline({"incident_id": inc_ids[0]})
        logger.info(f"RocketRide SDK client execution result: {sdk_res}")

        # 2. Test batch processing engine
        batch_service = BatchService()
        batch_res = await batch_service.process_batch(inc_ids, db)

        print("\n=======================================================")
        print("          ROCKETRIDE BATCH RUN TELEMETRY               ")
        print("=======================================================")
        print(f"Record Count                 : {batch_res['record_count']}")
        print(f"Successful Runs              : {batch_res['successful_runs']}")
        print(f"Wall Clock Time (sec)        : {batch_res['wall_clock_time_seconds']}s")
        print(f"Avg Time per Record          : {batch_res['average_time_per_record_sec']}s")
        print(f"Total Tokens Consumed        : {batch_res['total_tokens_consumed']}")
        print(f"Estimated Total Cost (USD)   : ${batch_res['estimated_total_cost_usd']}")
        print(f"Cost per Record (USD)        : ${batch_res['cost_per_record_usd']}")
        print(f"Human Gate Escalation Count  : {batch_res['human_gate_escalation_count']}")
        print(f"Engine                       : {batch_res['engine']}")
        print("=======================================================\n")

        assert batch_res["record_count"] > 0
        assert batch_res["wall_clock_time_seconds"] >= 0
        assert "estimated_total_cost_usd" in batch_res

        logger.info("All RocketRide compliance tests PASSED successfully!")
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(test_rocketride_compliance())
