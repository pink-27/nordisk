"""
Benchmark Data Loader Service

This service loads industry and peer benchmark data from JSON files
and populates the database with benchmark reference data.
"""

import json
import os
from typing import Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.benchmarking import IndustryBenchmark, PeerBenchmark
import logging

logger = logging.getLogger(__name__)


class BenchmarkDataLoader:
    """Service for loading benchmark reference data"""
    
    def __init__(self):
        self.data_path = "app/data/benchmarks"
    
    async def load_industry_benchmarks(self, db: Session) -> int:
        """Load industry benchmark data from JSON file"""
        try:
            filepath = os.path.join(self.data_path, "industry_benchmarks.json")
            
            if not os.path.exists(filepath):
                logger.warning(f"Industry benchmarks file not found: {filepath}")
                return 0
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            loaded_count = 0
            
            for industry, categories in data.items():
                for benchmark_data in categories:
                    # Check if benchmark already exists
                    existing = db.query(IndustryBenchmark).filter(
                        IndustryBenchmark.industry == industry,
                        IndustryBenchmark.category == benchmark_data['category'],
                        IndustryBenchmark.metric_name == benchmark_data['metric_name']
                    ).first()
                    
                    if existing:
                        # Update existing benchmark
                        existing.average_value = benchmark_data['average_value']
                        existing.median_value = benchmark_data['median_value']
                        existing.percentile_25 = benchmark_data['percentile_25']
                        existing.percentile_75 = benchmark_data['percentile_75']
                        existing.percentile_90 = benchmark_data['percentile_90']
                        existing.sample_size = benchmark_data['sample_size']
                        existing.last_updated = datetime.utcnow()
                        logger.info(f"Updated industry benchmark: {industry} - {benchmark_data['category']} - {benchmark_data['metric_name']}")
                    else:
                        # Create new benchmark
                        benchmark = IndustryBenchmark(
                            industry=industry,
                            category=benchmark_data['category'],
                            metric_name=benchmark_data['metric_name'],
                            average_value=benchmark_data['average_value'],
                            median_value=benchmark_data['median_value'],
                            percentile_25=benchmark_data['percentile_25'],
                            percentile_75=benchmark_data['percentile_75'],
                            percentile_90=benchmark_data['percentile_90'],
                            sample_size=benchmark_data['sample_size']
                        )
                        db.add(benchmark)
                        loaded_count += 1
                        logger.info(f"Created industry benchmark: {industry} - {benchmark_data['category']} - {benchmark_data['metric_name']}")
            
            db.commit()
            logger.info(f"Successfully loaded {loaded_count} industry benchmarks")
            return loaded_count
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error loading industry benchmarks: {str(e)}")
            raise
    
    async def load_peer_benchmarks(self, db: Session) -> int:
        """Load peer benchmark data from JSON file"""
        try:
            filepath = os.path.join(self.data_path, "peer_benchmarks.json")
            
            if not os.path.exists(filepath):
                logger.warning(f"Peer benchmarks file not found: {filepath}")
                return 0
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            loaded_count = 0
            
            for peer_group, size_groups in data.items():
                for organization_size, industry_sectors in size_groups.items():
                    for industry_sector, benchmarks in industry_sectors.items():
                        for benchmark_data in benchmarks:
                            # Check if benchmark already exists
                            existing = db.query(PeerBenchmark).filter(
                                PeerBenchmark.peer_group == peer_group,
                                PeerBenchmark.organization_size == organization_size,
                                PeerBenchmark.industry_sector == industry_sector,
                                PeerBenchmark.category == benchmark_data['category'],
                                PeerBenchmark.metric_name == benchmark_data['metric_name']
                            ).first()
                            
                            if existing:
                                # Update existing benchmark
                                existing.average_score = benchmark_data['average_score']
                                existing.top_quartile_score = benchmark_data['top_quartile_score']
                                existing.median_score = benchmark_data['median_score']
                                existing.bottom_quartile_score = benchmark_data['bottom_quartile_score']
                                existing.sample_size = benchmark_data['sample_size']
                                existing.last_updated = datetime.utcnow()
                                logger.info(f"Updated peer benchmark: {peer_group} - {organization_size} - {industry_sector} - {benchmark_data['category']} - {benchmark_data['metric_name']}")
                            else:
                                # Create new benchmark
                                benchmark = PeerBenchmark(
                                    peer_group=peer_group,
                                    organization_size=organization_size,
                                    industry_sector=industry_sector,
                                    category=benchmark_data['category'],
                                    metric_name=benchmark_data['metric_name'],
                                    average_score=benchmark_data['average_score'],
                                    top_quartile_score=benchmark_data['top_quartile_score'],
                                    median_score=benchmark_data['median_score'],
                                    bottom_quartile_score=benchmark_data['bottom_quartile_score'],
                                    sample_size=benchmark_data['sample_size']
                                )
                                db.add(benchmark)
                                loaded_count += 1
                                logger.info(f"Created peer benchmark: {peer_group} - {organization_size} - {industry_sector} - {benchmark_data['category']} - {benchmark_data['metric_name']}")
            
            db.commit()
            logger.info(f"Successfully loaded {loaded_count} peer benchmarks")
            return loaded_count
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error loading peer benchmarks: {str(e)}")
            raise
    
    async def load_all_benchmarks(self, db: Session) -> Dict[str, int]:
        """Load all benchmark data"""
        try:
            industry_count = await self.load_industry_benchmarks(db)
            peer_count = await self.load_peer_benchmarks(db)
            
            return {
                "industry_benchmarks": industry_count,
                "peer_benchmarks": peer_count,
                "total": industry_count + peer_count
            }
            
        except Exception as e:
            logger.error(f"Error loading all benchmarks: {str(e)}")
            raise
    
    def get_available_industries(self) -> list:
        """Get list of available industries from benchmark data"""
        try:
            filepath = os.path.join(self.data_path, "industry_benchmarks.json")
            
            if not os.path.exists(filepath):
                return []
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return list(data.keys())
            
        except Exception as e:
            logger.error(f"Error getting available industries: {str(e)}")
            return []
    
    def get_available_peer_groups(self) -> Dict[str, Any]:
        """Get available peer group configurations"""
        try:
            filepath = os.path.join(self.data_path, "peer_benchmarks.json")
            
            if not os.path.exists(filepath):
                return {}
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extract structure information
            result = {}
            for peer_group, size_groups in data.items():
                result[peer_group] = {
                    "organization_sizes": list(size_groups.keys()),
                    "industry_sectors": []
                }
                
                # Get all industry sectors across size groups
                all_sectors = set()
                for size_group, industry_sectors in size_groups.items():
                    all_sectors.update(industry_sectors.keys())
                
                result[peer_group]["industry_sectors"] = list(all_sectors)
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting available peer groups: {str(e)}")
            return {}