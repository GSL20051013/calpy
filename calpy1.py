from __future__ import annotations
from dataclasses import dataclass, field, replace
from fractions import Fraction
from functools import singledispatchmethod 
from typing import Self, Literal
import sys

class lazydispatch:
    __slots__ = ('func', 'registry')

    def __init__(self, func):
        self.func = func
        self.registry = []

    def register(self, cls=None):
        def decorator(method):
            if cls is not None and not callable(cls):
                hint = cls
            else:
                hint = method.__annotations__[method.__code__.co_varnames[1]]
            
            self.registry.append((hint, method))
            return method
        
        return decorator(cls) if callable(cls) else decorator

    def __get__(self, instance, owner):
        sdm = singledispatchmethod(self.func)
        
        globalns = sys.modules[owner.__module__].__dict__
        
        for hint, method in self.registry:
            if isinstance(hint, str):
                hint = owner if hint == owner.__name__ else eval(hint, globalns)
            sdm.register(hint, method)
            
        setattr(owner, self.func.__name__, sdm)
        return sdm.__get__(instance, owner)

@dataclass(slots=True)
class Mathbook:
    items: dict = field(default_factory=dict)

    def __getitem__(self, key):
        if key == 'num':
            return self.items.get(key, Fraction('0'))
        return self.items.get(key)

    def __setitem__(self, key, value):
        self.items[key] = value
        
    def __delitem__(self, key):
        if key in self.items:
            del self.items[key]

    def add(self, key, value):
        self.items[key] = value
    
@dataclass(slots=True)
class MathObject:   

    def __call__(self,other):
        return self * other

    def __getitem__(self,other):
        return self * other
    
    def __lshift__(self, other): # less than equation
        pass

    def __rshift__(self, other): # greater than equation
        pass
    
    def __ilshift__(self, other): # less than or equal equation 
        pass

    def __irshift__(self, other): # greater than or equal equation
        pass

@dataclass(slots=True)
class axn:

    coefficient:Fraction = Fraction('1')
    exponent:Fraction = Fraction('1')

    def __weakeq__(self,value):
        return isinstance(value,axn)

    def __neg__(self) -> Self:
        return replace(self, coefficient = -self.coefficient)
    
    def __invert__(self) -> Self:
        return replace(self, exponent = -self.exponent)
    
    def __lt__(self, other):
        if not isinstance(other, axn) or not self.__weakeq__(other):
            return NotImplemented
        
        if self.exponent % 2 != 0 or other.exponent % 2 != 0:
            return NotImplemented
        
        if self.coefficient == other.coefficient:
            if self.coefficient > 0:
                return self.exponent < other.exponent
            return self.exponent > other.exponent
            
        if self.exponent == other.exponent:
            if self.exponent > 0:
                return self.coefficient < other.coefficient
            return self.coefficient > other.coefficient

        return NotImplemented

    def __le__(self, other):
        if self == other:
            return True
        return self < other
    
    def __gt__(self, other):
            if not isinstance(other, axn) or not self.__weakeq__(other):
                return NotImplemented
            if self.exponent % 2 != 0 or other.exponent % 2 != 0:
                return NotImplemented
            
            if self.coefficient == other.coefficient:
                if self.coefficient > 0:
                    return self.exponent > other.exponent
                return self.exponent < other.exponent
                
            if self.exponent == other.exponent:
                if self.exponent > 0:
                    return self.coefficient > other.coefficient
                return self.coefficient < other.coefficient

            return NotImplemented
    
    def __ge__(self, other):
        if self == other:
            return True
        return self > other  
    
@dataclass(slots=True)
class Concept(MathObject):
    
    name:str = "UNKNOWN"
    value:Fraction = field(default=None,compare=False)

    def __deep_copy__(self,memo):
        return self
# =========================================================

    @lazydispatch
    def __weak_eq__(self,other):
        return False
    
    @__weak_eq__.register
    def _(self,other:Concept):
        return self.name == other.name
    
    @__weak_eq__.register
    def _(self,other:ConceptWrapper):
        return self.name == other.concept.name
# =========================================================

    @lazydispatch
    def __add__(self, other):
        return other + self
    
    @__add__.register
    def _(self,other:int|float|Fraction):
        if other == 0:
            return self
        return Container.from_values(self, Fraction(other), operator="+")
        
    @__add__.register
    def _(self,other:Concept):
        if other is self:
            return ConceptWrapper(concept=self,coefficient=Fraction('2'))
        return Container.from_values(ConceptWrapper(concept=self), ConceptWrapper(concept=other), operator="+")
    
    def __radd__(self, other):
        return self + other
# =========================================================

    @lazydispatch
    def __sub__(self, other):
        return -(other-self)
    
    @__sub__.register
    def _(self,other:int|float|Fraction):
        return self + (-Fraction(other))

    @__sub__.register
    def _(self,other:Concept):
        if other is self:
            return Fraction('0')
        return self + (-ConceptWrapper(concept=other))
    
    def __rsub__(self, other):
        return -(self-other)
# =========================================================

    @lazydispatch
    def __mul__(self, other):
        return other * self
    
    @__mul__.register
    def _(self,other:int|float|Fraction):
        if other == 0: return Fraction('0')
        return ConceptWrapper(concept=self, coefficient=Fraction(other))

    @__mul__.register
    def _(self,other:Concept):
        if other is self:
            return ConceptWrapper(concept=self, exponent=Fraction('2'))
        return Container.from_values(ConceptWrapper(concept=self), ConceptWrapper(concept=other), operator="*")
    
    def __rmul__(self, other):
        self*other
# =========================================================

    @lazydispatch
    def __truediv__(self, other):
        return ~(other/self)
    
    @__truediv__.register
    def _(self,other:int|float|Fraction):
        if other == 0: raise ZeroDivisionError
        return ConceptWrapper(concept=self, coefficient=Fraction('1', Fraction(other)))

    @__truediv__.register
    def _(self,other:Concept):
        if other is self: return Fraction('1')
        return Container.from_values(ConceptWrapper(concept=self), ~ConceptWrapper(concept=other), operator="*")
    
    def __rtruediv__(self, other):
         return other * ConceptWrapper(self,exponent=Fraction('-1'))


@dataclass(slots=True)
class ConceptWrapper(axn):

    concept:Concept = None
    
    @lazydispatch
    def __weak_eq__(self,other):
        return False
    
    @__weak_eq__.register
    def _(self,other:Concept):
        return self.concept.name == other.name
    
    @__weak_eq__.register
    def _(self,other:ConceptWrapper):
        return self.concept.name == other.concept.name

    @lazydispatch
    def __add__(self, other):
        return other + self
    
    @__add__.register
    def _(self,other:int|float|Fraction):
        if other == 0: return self
        return Container.from_values(self, Fraction(other), operator="+")

    @__add__.register
    def _(self,other:Concept):
        return self + ConceptWrapper(concept=other)

    @__add__.register
    def _(self,other:ConceptWrapper):
        if self.__weak_eq__(other) and self.exponent == other.exponent:
            new_coeff = self.coefficient + other.coefficient
            if new_coeff == 0: return Fraction('0')
            return replace(self, coefficient=new_coeff)
        return Container.from_values(self, other, operator="+")

    @lazydispatch
    def __sub__(self, other):
        return -(other-self)
    
    @__sub__.register
    def _(self,other:int|float|Fraction):
        return self + (-Fraction(other))

    @__sub__.register
    def _(self,other:Concept):
        return self + (-ConceptWrapper(concept=other))

    @__sub__.register
    def _(self,other:ConceptWrapper):
        return self + (-other)

    @lazydispatch
    def __mul__(self, other):
        return other * self
    
    @__mul__.register
    def _(self,other:int|float|Fraction):
        if other == 0: return Fraction('0')
        return replace(self, coefficient=self.coefficient * Fraction(other))

    @__mul__.register
    def _(self,other:Concept):
        return self * ConceptWrapper(concept=other)

    @__mul__.register
    def _(self,other:ConceptWrapper):
        if self.__weak_eq__(other):
            new_exp = self.exponent + other.exponent
            if new_exp == 0: return self.coefficient * other.coefficient
            return replace(self, exponent=new_exp, coefficient=self.coefficient * other.coefficient)
        return Container.from_values(self, other, operator="*")
    
    @lazydispatch
    def __truediv__(self, other):
        return ~(other/self)
    
    @__truediv__.register
    def _(self,other:int|float|Fraction):
        if other == 0: raise ZeroDivisionError
        return replace(self, coefficient=self.coefficient / Fraction(other))

    @__truediv__.register
    def _(self,other:Concept):
        return self * (~ConceptWrapper(concept=other))

    @__truediv__.register
    def _(self,other:ConceptWrapper):
        return self * (~other)

@dataclass(slots=True)
class Container(axn,MathObject):

    operator:Literal["^", "*", "+"] = "+"
    values:Mathbook = field(default_factory=Mathbook)

    @classmethod
    def from_values(cls, *args:int|float|Fraction|ConceptWrapper|Container, operator:Literal["^", "*", "+"] = "+"):
        book = Mathbook()
        container = cls(operator=operator, values=book)
        for arg in args:
            container = container + arg if operator == "+" else container * arg
        return container

    @lazydispatch
    def __add__(self, other):
        raise NotImplementedError(f"{type(other)} is not supported yet")
    
    @__add__.register
    def _(self,other:int|float|Fraction):
        if self.operator == "+":
            new_values = Mathbook(items=self.values.items.copy()) # Enforce immutability
            new_values['num'] = new_values['num'] + Fraction(other)
            if new_values['num'] == 0: del new_values['num']
            return replace(self, values=new_values)
        return Container.from_values(self, Fraction(other), operator="+")

    @__add__.register
    def _(self,other:Concept):
        return self + ConceptWrapper(concept=other)

    @__add__.register
    def _(self,other:ConceptWrapper):
        if self.operator == "+":
            key = other.concept.name
            new_values = Mathbook(items=self.values.items.copy())
            if key in new_values.items:
                existing = new_values[key]
                new_coeff = existing.coefficient + other.coefficient
                if new_coeff == 0:
                    del new_values[key]
                else:
                    new_values[key] = replace(existing, coefficient=new_coeff)
            else:
                new_values[key] = other
            return replace(self, values=new_values)
        return Container.from_values(self, other, operator="+")

    @__add__.register
    def _(self,other:Container):
        if self.operator == "+" and other.operator == "+" and self.exponent == other.exponent:
            res = self
            for val in other.values.items.values():
                res = res + val
            return res
        return Container.from_values(self, other, operator="+")

    @lazydispatch
    def __sub__(self, other):
        raise NotImplementedError(f"{type(other)} is not supported yet")
    
    @__sub__.register
    def _(self,other:int|float|Fraction):
        return self + (-Fraction(other))

    @__sub__.register
    def _(self,other:Concept):
        return self + (-ConceptWrapper(concept=other))

    @__sub__.register
    def _(self,other:ConceptWrapper):
        return self + (-other)

    @__sub__.register
    def _(self,other:Container):
        return self + (-other)

    @lazydispatch
    def __mul__(self, other):
        raise NotImplementedError(f"{type(other)} is not supported yet")
    
    @__mul__.register
    def _(self,other:int|float|Fraction):
        if other == 0: return Fraction('0')
        return replace(self, coefficient=self.coefficient * Fraction(other))

    @__mul__.register
    def _(self,other:Concept):
        return self * ConceptWrapper(concept=other)

    @__mul__.register
    def _(self,other:ConceptWrapper):
        if self.operator == "*":
            key = other.concept.name
            new_values = Mathbook(items=self.values.items.copy())
            if key in new_values.items:
                existing = new_values[key]
                new_exp = existing.exponent + other.exponent
                if new_exp == 0:
                    del new_values[key]
                else:
                    new_values[key] = replace(existing, exponent=new_exp)
            else:
                new_values[key] = other
            return replace(self, values=new_values)
        return Container.from_values(self, other, operator="*")

    @__mul__.register
    def _(self,other:Container):
        if self.operator == "*" and other.operator == "*" and self.exponent == other.exponent:
            res = self
            for val in other.values.items.values():
                res = res * val
            return res
        return Container.from_values(self, other, operator="*")

    @lazydispatch
    def __truediv__(self, other):
        raise NotImplementedError(f"{type(other)} is not supported yet")
    
    @__truediv__.register
    def _(self,other:int|float|Fraction):
        if other == 0: raise ZeroDivisionError
        return self * Fraction('1', Fraction(other))

    @__truediv__.register
    def _(self,other:Concept):
        return self * (~ConceptWrapper(concept=other))

    @__truediv__.register
    def _(self,other:ConceptWrapper):
        return self * (~other)

    @__truediv__.register
    def _(self,other:Container):
        return self * (~other)
    
print(Concept("x")+2)
