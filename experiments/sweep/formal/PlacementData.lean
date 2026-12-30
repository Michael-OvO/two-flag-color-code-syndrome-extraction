import Minimal

namespace TwoFlag.Chain.Census

def dataSlot : Target → Option Sharp.Slot
  | .data i => some i
  | .flag _ => none

def dataList (es : List Target) : List Sharp.Slot := es.filterMap dataSlot

def canonical (S : Gadget) : Prop := dataList S.events = Sharp.slots

theorem data_perm (S : Gadget) : (dataList S.events).Perm Sharp.slots :=
  S.layout.filterMap dataSlot

end TwoFlag.Chain.Census
