from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from sqlalchemy import Column, Integer, String, Date, Boolean, ForeignKey, select
from pydantic import BaseModel, field_validator, Field
from datetime import date, datetime, timedelta
from typing import List, Optional
import os
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="КИБА API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

DATABASE_URL = "sqlite+aiosqlite:///./rental_service.db"

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


class RealEstate(Base):
    __tablename__ = "real_estate"

    id = Column(Integer, primary_key=True, index=True)
    property_type = Column(String, nullable=False)
    address = Column(String, nullable=False, unique=True)
    bedrooms = Column(Integer, nullable=False)
    rooms = Column(Integer, nullable=False)
    price_per_day = Column(Integer, nullable=False)
    is_booked = Column(Boolean, default=False)

    orders = relationship("Orders", back_populates="real_estate")


class Orders(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String, nullable=False)
    real_estate_id = Column(Integer, ForeignKey('real_estate.id'), nullable=False)
    check_in_date = Column(Date, nullable=False)
    check_out_date = Column(Date, nullable=False)
    created_at = Column(Date, default=datetime.utcnow().date())

    real_estate = relationship("RealEstate", back_populates="orders")

    @property
    def total_price(self):
        if self.check_in_date and self.check_out_date and self.real_estate:
            days = (self.check_out_date - self.check_in_date).days
            return days * self.real_estate.price_per_day
        return 0


class RealEstateCreateSchema(BaseModel):
    property_type: str = Field(...)
    address: str
    bedrooms: int = Field(..., gt=0)
    rooms: int = Field(..., gt=0)
    price_per_day: int = Field(..., gt=0)


class RealEstateResponseSchema(BaseModel):
    id: int
    property_type: str
    address: str
    bedrooms: int
    rooms: int
    price_per_day: int
    is_booked: bool

    class Config:
        from_attributes = True


class OrderCreateSchema(BaseModel):
    customer_name: str
    real_estate_id: int
    check_in_date: date
    check_out_date: date

    @field_validator('check_out_date')
    def validate_dates(cls, check_out_date, info):
        if 'check_in_date' in info.data:
            if check_out_date <= info.data['check_in_date']:
                raise ValueError('Дата выезда должна быть позже даты заезда')
        return check_out_date


class OrderUpdate(BaseModel):
    new_date: date

    @field_validator('new_date')
    def validate_new_date(cls, new_date):
        if new_date < datetime.now().date():
            raise ValueError('Новая дата не может быть в прошлом')
        return new_date


class OrderResponse(BaseModel):
    id: int
    customer_name: str
    real_estate_id: int
    real_estate: RealEstateResponseSchema
    check_in_date: date
    check_out_date: date
    created_at: date
    total_price: int

    class Config:
        from_attributes = True


@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await initialize_real_estate()


async def initialize_real_estate():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(RealEstate))
        existing_real_estate = result.scalars().all()

        if not existing_real_estate:
            real_estate_data = [
                {"property_type": "Дом", "address": "9 Альта-Плейс", "bedrooms": 6, "rooms": 7, "price_per_day": 4500},
                {"property_type": "Дом", "address": "11 Броудж-авеню", "bedrooms": 4, "rooms": 6,
                 "price_per_day": 4000},
                {"property_type": "Дом", "address": "1 Лесбос-Лейн", "bedrooms": 9, "rooms": 11, "price_per_day": 7000},
                {"property_type": "Квартира", "address": "5 Чам-стрит", "bedrooms": 3, "rooms": 2,
                 "price_per_day": 3000},
                {"property_type": "Квартира", "address": "4 Гринвич-Вей", "bedrooms": 5, "rooms": 4,
                 "price_per_day": 4000},
                {"property_type": "Квартира", "address": "12 Гринвич-Вей", "bedrooms": 4, "rooms": 3,
                 "price_per_day": 3500},
                {"property_type": "Вилла", "address": "3 Лагуна-Плейс", "bedrooms": 8, "rooms": 12,
                 "price_per_day": 8000},
                {"property_type": "Вилла", "address": "4 Лагуна-Плейс", "bedrooms": 7, "rooms": 10,
                 "price_per_day": 7500},
                {"property_type": "Пентхаус", "address": "Казино Diamond", "bedrooms": 12, "rooms": 20,
                 "price_per_day": 20000},
            ]

            for estate in real_estate_data:
                db_estate = RealEstate(**estate)
                session.add(db_estate)

            await session.commit()


@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("index.html", "r", encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content)


@app.get("/api/real-estate/", response_model=List[RealEstateResponseSchema])
async def get_real_estate(
        is_available: Optional[bool] = None,
        min_price: Optional[int] = None,
        max_price: Optional[int] = None,
        property_type: Optional[str] = None,
        session: AsyncSession = Depends(get_db)
):
    query = select(RealEstate)

    if is_available is not None:
        query = query.where(RealEstate.is_booked == False)

    if min_price is not None:
        query = query.where(RealEstate.price_per_day >= min_price)

    if max_price is not None:
        query = query.where(RealEstate.price_per_day <= max_price)

    if property_type:
        query = query.where(RealEstate.property_type == property_type)

    result = await session.execute(query)
    return result.scalars().all()


@app.get("/api/real-estate/{real_estate_id}/", response_model=RealEstateResponseSchema)
async def get_real_estate_by_id(
        real_estate_id: int,
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(select(RealEstate).where(RealEstate.id == real_estate_id))
    real_estate = result.scalar_one_or_none()

    if not real_estate:
        raise HTTPException(status_code=404, detail="Недвижимость не найдена")

    return real_estate


import sqlalchemy.orm


@app.get("/api/orders/", response_model=List[OrderResponse])
async def get_orders(session: AsyncSession = Depends(get_db)):
    result = await session.execute(
        select(Orders).options(
            sqlalchemy.orm.selectinload(Orders.real_estate)
        )
    )
    return result.scalars().all()


@app.post("/api/orders/", response_model=OrderResponse)
async def create_order(
        order: OrderCreateSchema,
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(RealEstate).where(RealEstate.id == order.real_estate_id)
    )
    real_estate = result.scalar_one_or_none()

    if not real_estate:
        raise HTTPException(status_code=404, detail="Недвижимость не найдена")

    if real_estate.is_booked:
        raise HTTPException(status_code=400, detail="Недвижимость уже забронирована")

    existing_orders = await session.execute(
        select(Orders).where(
            (Orders.real_estate_id == order.real_estate_id) &
            (
                    (Orders.check_in_date <= order.check_out_date) &
                    (Orders.check_out_date >= order.check_in_date)
            )
        )
    )

    if existing_orders.scalars().first():
        raise HTTPException(status_code=400, detail="Недвижимость занята на выбранные даты")

    db_order = Orders(**order.model_dump())
    session.add(db_order)
    real_estate.is_booked = True

    await session.commit()
    await session.refresh(db_order)
    await session.refresh(db_order, attribute_names=["real_estate"])

    return db_order


@app.delete("/api/orders/{order_id}/")
async def delete_order(
        order_id: int,
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Orders).where(Orders.id == order_id).options(
            sqlalchemy.orm.selectinload(Orders.real_estate)
        )
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    if order.real_estate:
        order.real_estate.is_booked = False

    await session.delete(order)
    await session.commit()

    return {"message": f"Заявка {order_id} успешно удалена"}


@app.patch("/api/orders/{order_id}/reschedule/", response_model=OrderResponse)
async def reschedule_order(
        order_id: int,
        update_data: OrderUpdate,
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Orders).where(Orders.id == order_id).options(
            sqlalchemy.orm.selectinload(Orders.real_estate)
        )
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    existing_orders = await session.execute(
        select(Orders).where(
            (Orders.real_estate_id == order.real_estate_id) &
            (Orders.id != order_id) &
            (
                    (Orders.check_in_date <= update_data.new_date + timedelta(
                        days=(order.check_out_date - order.check_in_date).days)) &
                    (Orders.check_out_date >= update_data.new_date)
            )
        )
    )

    if existing_orders.scalars().first():
        raise HTTPException(status_code=400, detail="Недвижимость занята на выбранные даты")

    date_difference = (order.check_out_date - order.check_in_date).days
    order.check_in_date = update_data.new_date
    order.check_out_date = update_data.new_date + timedelta(days=date_difference)

    await session.commit()
    await session.refresh(order)

    return order


@app.get("/api/orders/{order_id}/", response_model=OrderResponse)
async def get_order_by_id(
        order_id: int,
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Orders).where(Orders.id == order_id).options(
            sqlalchemy.orm.selectinload(Orders.real_estate)
        )
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    return order


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)