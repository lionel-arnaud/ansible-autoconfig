from base64 import b64encode

from odoo import fields, models
from odoo.exceptions import UserError


class FecExportWizard(models.TransientModel):
    _inherit = "l10n_fr.fec.export.wizard"

    fec_file = fields.Binary(attachment=False, readonly=True)

    def create_fec_report_action(self):
        self.ensure_one()
        self.check_access("write")
        company = self.env.company
        if company.account_fiscal_country_id.code != "FR":
            raise UserError("Sélectionnez une société dont le pays fiscal est la France.")
        if self.date_from > self.date_to:
            raise UserError("La date de début doit précéder la date de fin.")
        if not self.test_file and (self.excluded_journal_ids or self.export_type != "official"):
            raise UserError("Un export définitif doit inclure tous les journaux et uniquement les écritures comptabilisées.")

        # A newly created wizard and a definitive export's fiscal lock belong
        # to this request. Use the native generator's same-cursor option.
        report = self.with_context(fec_test_mode=True).generate_fec()
        self.write({
            "filename": report["file_name"],
            "fec_file": b64encode(b"".join(report["file_content"])),
        })
        return {
            "type": "ir.actions.act_url",
            "url": (
                f"/web/content/{self._name}/{self.id}/fec_file"
                "?filename_field=filename&download=true&nocache=true"
            ),
            "target": "download",
        }
