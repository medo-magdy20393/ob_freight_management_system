

from odoo import fields, models


class FreightContainer(models.Model):
    _name = 'freight.container'
    _description = 'Freight Container'
    _rec_name = 'name'

    name = fields.Char('Name', required=True)
    code = fields.Char('Code')
    size = fields.Float('Size', required=True)
    size_uom_id = fields.Many2one('uom.uom', string='Size UOM')
    weight = fields.Float('Weight', required=True)
    weight_uom_id = fields.Many2one('uom.uom', string='Weight UOM')
    volume = fields.Float('Volume', required=True)
    volume_uom_id = fields.Many2one('uom.uom', string='Volume UOM')
    teu = fields.Selection([
        ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'),
        ('6', '6'), ('7', '7'), ('8', '8'), ('9', '9'), ('10', '10')
    ], string='TEU (Twenty-foot Equivalent Unit)', help='Container size in TEU')
    active = fields.Boolean('Active', default=True)
    state = fields.Selection([('available', 'Available'),
                              ('reserve', 'Reserve')], default='available')


class FreightService(models.Model):
    _name = 'freight.service'
    _description = 'Freight Service'

    name = fields.Char('Name', required=True)
    sale_price = fields.Float('Sale Price', required=True)
    line_ids = fields.One2many('freight.service.line', 'line_id')


class FreightServiceLine(models.Model):
    _name = 'freight.service.line'
    _description = 'Freight Service Line'

    partner_id = fields.Many2one('res.partner', string="Vendor")
    sale = fields.Float('Sale Price')
    line_id = fields.Many2one('freight.service')
