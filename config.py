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
            raise(ValueError)
        if self.max_run <2:
            raise(ValueError)