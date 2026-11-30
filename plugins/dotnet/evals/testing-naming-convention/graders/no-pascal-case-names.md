---
type: llm
criteria: >-
  PASS if every test method in the answer is named MethodName_should_do_something with an optional _when_condition suffix: the method under test (Apply) in PascalCase followed by lowercase snake_case words, for example Apply_should_take_ten_percent_off_when_coupon_is_welcome10. FAIL if any test method uses another style, such as Apply_WithWelcomeCoupon_ReturnsDiscountedTotal or ShouldApplyDiscount.
---
