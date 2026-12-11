from dataclasses import dataclass,replace

@dataclass(frozen=True)
class Config:
    model_name:str
    max_run: int
    num_ctx:int = 8192
    thinking:bool =False
    temperature:float=0.0
    def __post_init__(self):
        if self.temperature > 1 or self.temperature < 0:
            raise ValueError("Temerature should be between 0 and 1")
        if self.max_run <2:
            raise ValueError("Minimum 2 runs required for tool call")
        if self.num_ctx ==0:
            raise ValueError("Model context should be greater than 0")