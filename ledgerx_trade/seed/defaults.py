"""Starter data: common trade documents, two checklist templates, cost types. No rates, deadlines or fees: those are the user's."""

DOCUMENT_TYPES = [
	("Commercial Invoice", "Both"), ("Packing List", "Both"), ("Bill of Lading / Air Waybill", "Both"),
	("Certificate of Origin", "Both"), ("Insurance Certificate", "Both"), ("Purchase Order / Sales Contract", "Both"),
	("Inspection Certificate", "Both"), ("Customs Declaration", "Both"), ("Delivery Order", "Import"),
	("ACID Confirmation", "Import"), ("Proof of Payment", "Both"), ("Export Release Document", "Export"),
]

# template name -> (direction, [(document type, required)])
TEMPLATES = {
	"Standard Import": ("Import", [("Commercial Invoice", 1), ("Packing List", 1), ("Bill of Lading / Air Waybill", 1),
	                               ("Certificate of Origin", 1), ("ACID Confirmation", 1), ("Delivery Order", 1), ("Customs Declaration", 1),
	                               ("Insurance Certificate", 0), ("Inspection Certificate", 0), ("Proof of Payment", 0)]),
	"Standard Export": ("Export", [("Commercial Invoice", 1), ("Packing List", 1), ("Bill of Lading / Air Waybill", 1),
	                               ("Certificate of Origin", 1), ("Customs Declaration", 1), ("Export Release Document", 1),
	                               ("Insurance Certificate", 0), ("Inspection Certificate", 0), ("Proof of Payment", 0)]),
}

# name -> (category, capitalise into the landed cost)
COST_TYPES = {
	"Freight": ("Freight", 1), "Customs Duty": ("Customs Duty", 1), "Customs Clearance Fees": ("Clearance", 1),
	"Port and Terminal Charges": ("Port and Terminal", 1), "Inland Transport": ("Inland Transport", 1), "Insurance": ("Insurance", 1),
	"Bank Charges": ("Bank Charges", 0), "Demurrage": ("Demurrage", 0), "Exchange Difference": ("Exchange Difference", 0),
	"Other Costs": ("Other", 0),
}
