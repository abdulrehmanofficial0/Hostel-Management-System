from datetime import date
from decimal import Decimal
from typing import Dict, List

from pydantic import BaseModel


class RevenueSummaryReport(BaseModel):
    start_date: date
    end_date: date
    total_payments_collected: Decimal
    total_refunds_processed: Decimal
    net_revenue: Decimal
    total_expenses: Decimal
    net_operating_margin: Decimal
    by_payment_method: Dict[str, Decimal]


class OccupancyKPIReport(BaseModel):
    start_date: date
    end_date: date
    total_sellable_rooms: int
    available_sellable_room_nights: int
    occupied_room_nights: int
    occupancy_rate_percent: Decimal
    room_revenue: Decimal
    adr: Decimal
    revpar: Decimal
    cancellation_rate_percent: Decimal


class RoomTypePerformanceItem(BaseModel):
    room_type_id: int
    room_type_name: str
    bookings_count: int
    room_revenue: Decimal


class OperationalSummaryReport(BaseModel):
    arrivals_today: int
    departures_today: int
    in_house_guests: int
    rooms_by_status: Dict[str, int]
    open_housekeeping_tasks: int
    open_maintenance_requests: int
    restaurant_orders_today: int
    room_type_performance: List[RoomTypePerformanceItem] = []
