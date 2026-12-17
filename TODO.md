# TODO

Open technical points that are postponed. Planned features are listed in
README.md (section "Planned").

## IR protocols of the Momentum firmware

Alfred checks the `Protocol` of an `ir` trigger against a fixed list
(`irProtocols` in `alfred/model/buddyRule.py`). Buddy itself asks the
firmware (`infrared_get_protocol_by_name`). The list was taken from the
standard Flipper firmware: NEC, NECext, NEC42, NEC42ext, Samsung32, RC6, RC5,
RC5X, SIRC, SIRC15, SIRC20, Kaseikyo, RCA, Pioneer.

- Check which IR protocols the Momentum firmware knows and complete the list.
- Until then, a rule with a protocol that is missing from the list is wrongly
  shown as `Bad ir trigger`.
